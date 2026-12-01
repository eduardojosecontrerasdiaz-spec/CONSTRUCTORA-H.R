import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app import create_app
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.codigo_recuperacion import CodigoRecuperacion
from app.services.auth_service import (
    registrar_usuario,
    autenticar_o_registrar_con_google,
    solicitar_recuperacion_contrasena,
    verificar_codigo_recuperacion,
    restablecer_contrasena,
)


class TestSeguridadAutenticacionV2(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "a_very_secure_and_long_secret_key_for_v2_suite_2026"
        })
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Seed de roles
        self.rol_admin = Rol(nombre="Administrador", descripcion="Admin", estado=True)
        self.rol_jefe = Rol(nombre="Jefe", descripcion="Jefe", estado=True)
        self.rol_sup = Rol(nombre="Supervisor", descripcion="Supervisor", estado=True)
        self.rol_ing = Rol(nombre="Ingeniero", descripcion="Ingeniero", estado=True)
        self.rol_op = Rol(nombre="Operador", descripcion="Operador", estado=True)
        db.session.add_all([self.rol_admin, self.rol_jefe, self.rol_sup, self.rol_ing, self.rol_op])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_registro_publico_rechaza_rol_jefe_o_admin_y_fuerza_operador(self):
        """1. Intento de auto-registro con rol Jefe o Administrador debe ser rechazado."""
        # Intento vía servicio con rol 'Jefe' debe lanzar ValueError
        data = {
            "nombre": "Atacante",
            "apellido": "Escalamiento",
            "correo": "atacante@seguridad.com",
            "contrasena": "Password123!",
            "rol": "Jefe",
            "id_rol": self.rol_jefe.id_rol
        }
        with self.assertRaises(ValueError) as ctx:
            registrar_usuario(data)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Intento vía API endpoint con 'Administrador' debe retornar 400
        res = self.client.post("/api/auth/register", json={
            "nombre": "Atacante2",
            "apellido": "Escalamiento2",
            "correo": "atacante2@seguridad.com",
            "contrasena": "Password123!",
            "rol": "Administrador",
            "id_rol": self.rol_admin.id_rol
        })
        self.assertEqual(res.status_code, 400)
        self.assertIn("privilegios administrativos", res.get_json()["error"].lower())

        # Registro público legítimo asigna estrictamente Operador
        data_legit = {
            "nombre": "Usuario",
            "apellido": "Legitimo",
            "correo": "legitimo@seguridad.com",
            "contrasena": "Password123!"
        }
        user_legit = registrar_usuario(data_legit)
        self.assertEqual(user_legit.rol.nombre, "Operador")

    def test_login_google_con_correo_directo_sin_token_falla(self):
        """2. Login Google con correo directo sin token de firma debe fallar rotundamente."""
        res = self.client.post("/api/auth/google", json={
            "email": "victima@constructora.com"
        })
        self.assertEqual(res.status_code, 400)
        self.assertIn("credencial", res.get_json()["error"].lower())

    @patch("app.services.auth_service._verificar_token_google")
    def test_login_google_con_token_valido_asigna_operador_y_bloquea_elevacion(self, mock_verify):
        """3 y 4. Verificación de token auténtico y bloqueo de elevación de privilegios en Google auth."""
        mock_verify.return_value = {
            "email": "nuevo.google@constructora.com",
            "given_name": "Nuevo",
            "family_name": "Google",
            "email_verified": True
        }

        # Intento de inyectar rol 'Jefe' en la petición con Google debe ser rechazado con 400
        res_rechazo = self.client.post("/api/auth/google", json={
            "credential": "authentic_google_token_xyz",
            "rol": "Jefe",
            "id_rol": self.rol_jefe.id_rol
        })
        self.assertEqual(res_rechazo.status_code, 400)
        self.assertIn("privilegios administrativos", res_rechazo.get_json()["error"].lower())

        # Petición legítima con Google asigna obligatoriamente 'Operador'
        res = self.client.post("/api/auth/google", json={
            "credential": "authentic_google_token_xyz"
        })
        self.assertEqual(res.status_code, 201)
        body = res.get_json()
        self.assertEqual(body["usuario"]["correo"], "nuevo.google@constructora.com")
        # El rol DEBE ser Operador, nunca Jefe ni Administrador
        self.assertEqual(body["usuario"]["rol"], "Operador")

    def test_flujo_completo_recuperacion_contrasena_rf02(self):
        """16. Flujo completo de recuperación de contraseña (solicitud, verificación, reset, expiración, un solo uso)."""
        # Crear usuario previo
        data_user = {
            "nombre": "Usuario",
            "apellido": "Olvidadizo",
            "correo": "olvido@constructora.com",
            "contrasena": "AntiguaPassword123!"
        }
        user = registrar_usuario(data_user)

        # 1. Solicitud de código
        res_solicitud = solicitar_recuperacion_contrasena("olvido@constructora.com")
        self.assertTrue(res_solicitud["solicitado"])
        codigo = res_solicitud["codigo_dev"]
        self.assertEqual(len(codigo), 6)
        self.assertTrue(codigo.isdigit())

        # 2. Verificación de código válido
        res_verif = verificar_codigo_recuperacion("olvido@constructora.com", codigo)
        self.assertTrue(res_verif["valido"])

        # 3. Código erróneo debe fallar
        with self.assertRaises(ValueError):
            verificar_codigo_recuperacion("olvido@constructora.com", "000000")

        # 4. Restablecimiento exitoso con nueva contraseña
        res_reset = restablecer_contrasena("olvido@constructora.com", codigo, "NuevaPassword2026!")
        self.assertIn("restablecida", res_reset["mensaje"].lower())

        # Verificar que el hash cambió en BD
        db.session.refresh(user)
        from werkzeug.security import check_password_hash
        self.assertTrue(check_password_hash(user.contrasena, "NuevaPassword2026!"))

        # 5. Código de un solo uso: intentar reutilizar el mismo código debe fallar
        with self.assertRaises(ValueError) as ctx:
            restablecer_contrasena("olvido@constructora.com", codigo, "OtraPasswordMas!")
        self.assertIn("utilizado", str(ctx.exception).lower())

        # 6. Código expirado
        res_exp = solicitar_recuperacion_contrasena("olvido@constructora.com")
        cod_exp = res_exp["codigo_dev"]
        # Manipular fecha_expiracion para simular vencimiento
        reg_cod = CodigoRecuperacion.query.filter_by(id_usuario=user.id_usuario, utilizado=False).order_by(CodigoRecuperacion.id_codigo.desc()).first()
        reg_cod.fecha_expiracion = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.session.commit()

        with self.assertRaises(ValueError) as ctx:
            verificar_codigo_recuperacion("olvido@constructora.com", cod_exp)
        self.assertIn("expirado", str(ctx.exception).lower())

        # 7. No enumeración de correos inexistentes
        res_inexistente = solicitar_recuperacion_contrasena("noexiste@empresa.com")
        self.assertTrue(res_inexistente["solicitado"])
        self.assertIsNone(res_inexistente.get("codigo_dev"))

    def test_codigo_recuperacion_no_se_imprime_en_logs(self):
        """Punto 4: Los códigos de recuperación NUNCA deben imprimirse en logs, ni siquiera con TESTING/DEBUG."""
        data_user = {
            "nombre": "Seguridad",
            "apellido": "Logs",
            "correo": "seguridad_logs@constructora.com",
            "contrasena": "Password123!"
        }
        registrar_usuario(data_user)

        with self.assertLogs("app.services.auth_service", level="INFO") as captured_logs:
            res = solicitar_recuperacion_contrasena("seguridad_logs@constructora.com")
            codigo = res["codigo_dev"]
            self.assertIsNotNone(codigo)
            self.assertEqual(len(codigo), 6)

        # Verificar que el código secreto no aparece en ninguno de los registros de log
        for log_msg in captured_logs.output:
            self.assertNotIn(codigo, log_msg)
            self.assertNotIn(f": {codigo}", log_msg)


if __name__ == "__main__":
    unittest.main()
