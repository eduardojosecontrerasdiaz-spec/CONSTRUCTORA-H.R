import json
import unittest
from unittest.mock import patch
from app import create_app
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario


class TestAuthAPIRoutes(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test_secret_key"
        })
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        self.rol_admin = Rol(nombre="Administrador", descripcion="Admin", estado=True)
        self.rol_ing = Rol(nombre="Ingeniero", descripcion="Ingeniero", estado=True)
        self.rol_op = Rol(nombre="Operador", descripcion="Operador", estado=True)
        db.session.add_all([self.rol_admin, self.rol_ing, self.rol_op])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_api_roles_list(self):
        res = self.client.get("/api/auth/roles")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(len(data), 3)
        nombres = [r["nombre"] for r in data]
        self.assertIn("Ingeniero", nombres)

    @patch("app.services.auth_service._verificar_token_google")
    def test_api_google_auth_registro_nuevo(self, mock_verify):
        mock_verify.return_value = {
            "email": "nuevo.ingeniero@gmail.com",
            "nombre": "Miguel",
            "apellido": "Rodríguez",
            "email_verified": True
        }
        # Intento de enviar rol en el body es ignorado o rechazado; la autenticación usa el token
        payload = {
            "credential": "valid_google_token_123"
        }
        res = self.client.post(
            "/api/auth/google",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data["nuevo"])
        self.assertIn("token", data)
        self.assertEqual(data["usuario"]["correo"], "nuevo.ingeniero@gmail.com")
        self.assertEqual(data["usuario"]["rol"], "Operador")

    @patch("app.services.auth_service._verificar_token_google")
    def test_api_google_auth_login_existente(self, mock_verify):
        mock_verify.return_value = {
            "email": "migue@gmail.com",
            "nombre": "Miguel",
            "apellido": "Pérez",
            "email_verified": True
        }
        # Crear usuario primero
        payload_create = {
            "credential": "valid_google_token_migue"
        }
        self.client.post(
            "/api/auth/google",
            data=json.dumps(payload_create),
            content_type="application/json"
        )

        # Ahora hacer login con token auténtico de Google
        res = self.client.post(
            "/api/auth/google",
            data=json.dumps({"credential": "valid_google_token_migue"}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertFalse(data["nuevo"])
        self.assertEqual(data["usuario"]["correo"], "migue@gmail.com")
        self.assertEqual(data["usuario"]["rol"], "Operador")

    def test_api_google_auth_sin_credential_es_rechazado(self):
        # Envío vulnerable de correo directo sin token de Google
        res = self.client.post(
            "/api/auth/google",
            data=json.dumps({"email": "victima@gmail.com"}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertIn("credencial", data["error"].lower())


if __name__ == "__main__":
    unittest.main()
