import unittest
import time
import json
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta

from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import hashes, serialization
from cryptography import x509
from cryptography.x509.oid import NameOID
import jwt

from app import create_app
from app.config.database import db
from app.services.auth_service import _verificar_token_google, autenticar_o_registrar_con_google


class TestCorreccionGoogleAuth(unittest.TestCase):
    """
    Pruebas técnicas para el Punto 5:
    Verificación criptográfica real de Google ID Token:
    - Generación de clave RSA en memoria.
    - Firma de token JWT con Claims requeridos (iss, aud, iat, exp, email_verified).
    - Mockeo exclusivo de la obtención de certificados públicos.
    - Validación de firma criptográfica, emisor, audiencia y verificación de correo.
    - Desactivación segura cuando GOOGLE_CLIENT_ID no está configurado.
    """

    @classmethod
    def setUpClass(cls):
        # 1. Generar par de claves RSA en memoria
        cls.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )
        cls.public_key = cls.private_key.public_key()

        # 2. Generar certificado x509 autofirmado en memoria con la clave pública
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, "accounts.google.com")
        ])
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(cls.public_key)
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime.now(timezone.utc) - timedelta(days=1))
            .not_valid_after(datetime.now(timezone.utc) + timedelta(days=1))
            .sign(cls.private_key, hashes.SHA256())
        )
        cls.cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode("utf-8")
        cls.key_id = "test-google-key-id-2026"
        cls.client_id = "test-client-123.apps.googleusercontent.com"

        # Clave privada en PEM para firmar con PyJWT
        cls.private_pem = cls.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ).decode("utf-8")

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _generar_token_jwt(self, aud=None, iss="https://accounts.google.com", email="google.user@constructora.com",
                           email_verified=True, exp_delta=3600, key_pem=None, kid=None):
        ahora = int(time.time())
        payload = {
            "iss": iss,
            "aud": aud or self.client_id,
            "sub": "google-user-sub-998877",
            "email": email,
            "email_verified": email_verified,
            "given_name": "Google",
            "family_name": "User",
            "iat": ahora,
            "exp": ahora + exp_delta
        }
        headers = {
            "kid": kid or self.key_id
        }
        return jwt.encode(
            payload,
            key_pem or self.private_pem,
            algorithm="RS256",
            headers=headers
        )

    def test_desactivacion_segura_si_google_client_id_no_configurado(self):
        """Si GOOGLE_CLIENT_ID no está configurado, _verificar_token_google rechaza de forma segura."""
        with patch.dict(self.app.config, {"GOOGLE_CLIENT_ID": ""}):
            with self.assertRaises(ValueError) as ctx:
                _verificar_token_google("fake-token")
            self.assertTrue("desactivado" in str(ctx.exception).lower() or "google_client_id" in str(ctx.exception).lower())

    def test_verificacion_exitosa_token_rsa_con_mock_de_transporte_exclusivo(self):
        """Verificación criptográfica real: firma con RSA, transporte mockeado devolviendo cert x509."""
        token = self._generar_token_jwt()

        with patch.dict(self.app.config, {"GOOGLE_CLIENT_ID": self.client_id}):
            # Mockeamos únicamente la obtención de certificados públicos que hace google-auth
            with patch("google.auth.transport.requests.Request.__call__") as mock_request:
                mock_resp = MagicMock()
                mock_resp.status = 200
                mock_resp.data = json.dumps({self.key_id: self.cert_pem}).encode("utf-8")
                mock_request.return_value = mock_resp

                datos = _verificar_token_google(token)
                self.assertIsNotNone(datos)
                self.assertEqual(datos["email"], "google.user@constructora.com")
                self.assertEqual(datos["given_name"], "Google")
                self.assertEqual(datos["sub"], "google-user-sub-998877")

    def test_rechazo_firma_criptografica_invalida(self):
        """Firma generada con otra clave RSA no coincide con el certificado público publicado."""
        otra_clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        otra_privada_pem = otra_clave.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ).decode("utf-8")

        # Firmar token con la otra clave que no corresponde al certificado público publicado
        token_forjado = self._generar_token_jwt(key_pem=otra_privada_pem)

        with patch.dict(self.app.config, {"GOOGLE_CLIENT_ID": self.client_id}):
            with patch("google.auth.transport.requests.Request.__call__") as mock_request:
                mock_resp = MagicMock()
                mock_resp.status = 200
                mock_resp.data = json.dumps({self.key_id: self.cert_pem}).encode("utf-8")
                mock_request.return_value = mock_resp

                with self.assertRaises(ValueError) as ctx:
                    _verificar_token_google(token_forjado)
                self.assertTrue("signature" in str(ctx.exception).lower() or "firma" in str(ctx.exception).lower() or "inválido" in str(ctx.exception).lower())

    def test_rechazo_audiencia_distinta_a_google_client_id(self):
        """Si aud del token no coincide con GOOGLE_CLIENT_ID, la verificación falla."""
        token_otra_aud = self._generar_token_jwt(aud="otro-cliente-ajeno.apps.googleusercontent.com")

        with patch.dict(self.app.config, {"GOOGLE_CLIENT_ID": self.client_id}):
            with patch("google.auth.transport.requests.Request.__call__") as mock_request:
                mock_resp = MagicMock()
                mock_resp.status = 200
                mock_resp.data = json.dumps({self.key_id: self.cert_pem}).encode("utf-8")
                mock_request.return_value = mock_resp

                with self.assertRaises(ValueError) as ctx:
                    _verificar_token_google(token_otra_aud)
                self.assertTrue("audience" in str(ctx.exception).lower() or "audiencia" in str(ctx.exception).lower())

    def test_rechazo_correo_no_verificado_en_google(self):
        """Si email_verified es False, se rechaza inmediatamente por seguridad."""
        token_no_verif = self._generar_token_jwt(email_verified=False)

        with patch.dict(self.app.config, {"GOOGLE_CLIENT_ID": self.client_id}):
            with patch("google.auth.transport.requests.Request.__call__") as mock_request:
                mock_resp = MagicMock()
                mock_resp.status = 200
                mock_resp.data = json.dumps({self.key_id: self.cert_pem}).encode("utf-8")
                mock_request.return_value = mock_resp

                with self.assertRaises(ValueError) as ctx:
                    _verificar_token_google(token_no_verif)
                self.assertIn("verificado", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
