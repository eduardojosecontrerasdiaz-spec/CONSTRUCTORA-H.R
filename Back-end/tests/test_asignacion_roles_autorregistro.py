import unittest
from unittest.mock import patch
from app import create_app
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.services.auth_service import (
    registrar_usuario,
    autenticar_o_registrar_con_google
)


class TestAsignacionRolesAutorregistro(unittest.TestCase):
    """
    Pruebas técnicas obligatorias para la asignación de roles en el autorregistro:
    - Registro normal como Operador.
    - Intento de registro como Jefe.
    - Intento de registro como Administrador.
    - Envío de id_rol manipulado.
    - Envío de rol manipulado.
    - Ausencia del rol Operador.
    - Registro mediante Google intentando obtener privilegios administrativos.
    """

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "RATELIMIT_ENABLED": False
        })
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Poblar roles estándar
        self.rol_admin = Rol(nombre="Administrador", descripcion="Admin del sistema", estado=True)
        self.rol_jefe = Rol(nombre="Jefe", descripcion="Jefe de obras", estado=True)
        self.rol_operador = Rol(nombre="Operador", descripcion="Operador básico", estado=True)
        db.session.add_all([self.rol_admin, self.rol_jefe, self.rol_operador])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_1_registro_normal_como_operador(self):
        """1. Registro normal asigna exclusivamente el rol Operador."""
        data = {
            "nombre": "Pedro",
            "apellido": "Pérez",
            "correo": "pedro@empresa.com",
            "contrasena": "Password123!"
        }
        usuario = registrar_usuario(data, es_registro_publico=True)
        self.assertIsNotNone(usuario.id_usuario)
        self.assertEqual(usuario.rol.nombre, "Operador")
        self.assertEqual(usuario.id_rol, self.rol_operador.id_rol)

    def test_2_intento_registro_como_jefe_rechazado(self):
        """2. Intento de autorregistro seleccionando rol Jefe debe ser rechazado explícitamente."""
        data = {
            "nombre": "Atacante",
            "apellido": "Jefe",
            "correo": "intento_jefe@empresa.com",
            "contrasena": "Password123!",
            "rol": "Jefe"
        }
        with self.assertRaises(ValueError) as ctx:
            registrar_usuario(data, es_registro_publico=True)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Vía API endpoint debe retornar HTTP 400
        res = self.client.post("/api/auth/register", json=data)
        self.assertEqual(res.status_code, 400)
        self.assertIn("privilegios administrativos", res.get_json()["error"].lower())

    def test_3_intento_registro_como_administrador_rechazado(self):
        """3. Intento de autorregistro seleccionando rol Administrador debe ser rechazado explícitamente."""
        data = {
            "nombre": "Atacante",
            "apellido": "Admin",
            "correo": "intento_admin@empresa.com",
            "contrasena": "Password123!",
            "rol": "Administrador"
        }
        with self.assertRaises(ValueError) as ctx:
            registrar_usuario(data, es_registro_publico=True)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Vía API endpoint debe retornar HTTP 400
        res = self.client.post("/api/auth/register", json=data)
        self.assertEqual(res.status_code, 400)
        self.assertIn("privilegios administrativos", res.get_json()["error"].lower())

    def test_4_envio_id_rol_manipulado(self):
        """4. Envío de id_rol manipulado apuntando a un rol administrativo debe ser rechazado."""
        data = {
            "nombre": "Inyector",
            "apellido": "IdRol",
            "correo": "inyector_id@empresa.com",
            "contrasena": "Password123!",
            "id_rol": self.rol_admin.id_rol
        }
        with self.assertRaises(ValueError) as ctx:
            registrar_usuario(data, es_registro_publico=True)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Comprobar también con id de Jefe
        data["id_rol"] = self.rol_jefe.id_rol
        with self.assertRaises(ValueError) as ctx:
            registrar_usuario(data, es_registro_publico=True)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Si envía un id_rol arbitrario o inexistente (ej. 9999), no debe escalar a admin
        data["correo"] = "inyector_id_inexistente@empresa.com"
        data["id_rol"] = 99999
        usuario = registrar_usuario(data, es_registro_publico=True)
        self.assertEqual(usuario.rol.nombre, "Operador")

    def test_5_envio_rol_manipulado(self):
        """5. Envío de rol manipulado (variaciones de mayúsculas/minúsculas o nombres admin)."""
        variaciones_admin = ["admin", "ADMIN", "administrador", "jefe", "JEFE", "Jefe "]
        for v in variaciones_admin:
            with self.subTest(rol=v):
                data = {
                    "nombre": "Hacker",
                    "apellido": "Rol",
                    "correo": f"hacker_{v.strip().lower()}@empresa.com",
                    "contrasena": "Password123!",
                    "rol": v
                }
                with self.assertRaises(ValueError) as ctx:
                    registrar_usuario(data, es_registro_publico=True)
                self.assertIn("privilegios administrativos", str(ctx.exception).lower())

    def test_6_ausencia_del_rol_operador_falla_seguro(self):
        """6. Si no existe el rol Operador configurado, el registro debe fallar de manera segura sin crear admin."""
        # Eliminar el rol Operador de la base de datos
        db.session.delete(self.rol_operador)
        db.session.commit()

        data = {
            "nombre": "Inocente",
            "apellido": "SinRol",
            "correo": "sinrol@empresa.com",
            "contrasena": "Password123!"
        }
        with self.assertRaises(RuntimeError) as ctx:
            registrar_usuario(data, es_registro_publico=True)
        self.assertIn("operador", str(ctx.exception).lower())

        # Verificar que NO se creó ningún usuario y NO se asignó Administrador por defecto
        usr = Usuario.query.filter_by(correo="sinrol@empresa.com").first()
        self.assertIsNone(usr)

    @patch("app.services.auth_service._verificar_token_google")
    def test_7_registro_google_intentando_privilegios_administrativos(self, mock_verify):
        """7. Registro mediante Google intentando obtener privilegios administrativos debe ser rechazado."""
        mock_verify.return_value = {
            "email": "intento.google.admin@empresa.com",
            "given_name": "Google",
            "family_name": "Attacker",
            "email_verified": True
        }

        # Intento enviando rol='Administrador'
        datos_payload = {
            "credential": "mock_google_jwt_token",
            "rol": "Administrador"
        }
        with self.assertRaises(ValueError) as ctx:
            autenticar_o_registrar_con_google(datos_payload)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Intento enviando id_rol de Jefe
        datos_payload = {
            "credential": "mock_google_jwt_token",
            "id_rol": self.rol_jefe.id_rol
        }
        with self.assertRaises(ValueError) as ctx:
            autenticar_o_registrar_con_google(datos_payload)
        self.assertIn("privilegios administrativos", str(ctx.exception).lower())

        # Registro legítimo con Google asigna estrictamente Operador
        datos_legit = {
            "credential": "mock_google_jwt_token"
        }
        res = autenticar_o_registrar_con_google(datos_legit)
        self.assertTrue(res["nuevo"])
        self.assertEqual(res["usuario"]["rol"], "Operador")


if __name__ == "__main__":
    unittest.main()
