import unittest
from unittest.mock import patch
from flask import Flask
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.services.auth_service import (
    registrar_usuario,
    autenticar_usuario,
    autenticar_o_registrar_con_google,
    obtener_roles_activos,
    generar_token
)


class TestAuthService(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
        self.app.config["SECRET_KEY"] = "test_secret_key"

        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Roles iniciales
        self.rol = Rol(nombre="Administrador", descripcion="Admin", estado=True)
        self.rol_op = Rol(nombre="Operador", descripcion="Operador", estado=True)
        db.session.add_all([self.rol, self.rol_op])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_registrar_usuario_exitoso(self):
        # Registro público legítimo asigna rol Operador
        data = {
            "nombre": "Carlos",
            "apellido": "Gómez",
            "correo": "carlos@test.com",
            "contrasena": "password123",
            "id_rol": self.rol_op.id_rol
        }
        usuario = registrar_usuario(data)
        self.assertIsNotNone(usuario.id_usuario)
        self.assertEqual(usuario.correo, "carlos@test.com")
        self.assertNotEqual(usuario.contrasena, "password123")  # Hasheada
        # Protección de privilegio: Debe forzar rol Operador
        self.assertEqual(usuario.rol.nombre, "Operador")

    def test_registrar_usuario_correo_duplicado(self):
        data = {
            "nombre": "Carlos",
            "apellido": "Gómez",
            "correo": "carlos@test.com",
            "contrasena": "password123",
            "id_rol": self.rol_op.id_rol
        }
        registrar_usuario(data)
        with self.assertRaises(ValueError) as ctx:
            registrar_usuario(data)
        self.assertIn("Ya existe un usuario", str(ctx.exception))

    def test_autenticar_usuario_exitoso(self):
        data = {
            "nombre": "Carlos",
            "apellido": "Gómez",
            "correo": "carlos@test.com",
            "contrasena": "password123",
            "id_rol": self.rol_op.id_rol
        }
        registrar_usuario(data)
        resultado = autenticar_usuario("carlos@test.com", "password123")
        self.assertIn("token", resultado)
        self.assertIn("usuario", resultado)
        self.assertEqual(resultado["usuario"]["correo"], "carlos@test.com")

    def test_autenticar_usuario_credenciales_incorrectas(self):
        data = {
            "nombre": "Carlos",
            "apellido": "Gómez",
            "correo": "carlos@test.com",
            "contrasena": "password123",
            "id_rol": self.rol_op.id_rol
        }
        registrar_usuario(data)
        with self.assertRaises(ValueError) as ctx:
            autenticar_usuario("carlos@test.com", "wrongpass")
        self.assertIn("Credenciales inválidas", str(ctx.exception))

    @patch("app.services.auth_service._verificar_token_google")
    def test_autenticar_o_registrar_con_google_crea_usuario_y_asigna_rol(self, mock_verify):
        mock_verify.return_value = {
            "email": "migue.constructora@gmail.com",
            "nombre": "Miguel",
            "apellido": "Ángel",
            "email_verified": True
        }

        google_data = {
            "credential": "valid_mock_google_id_token"
        }
        resultado = autenticar_o_registrar_con_google(google_data)

        self.assertTrue(resultado["nuevo"])
        self.assertIn("token", resultado)
        self.assertEqual(resultado["usuario"]["correo"], "migue.constructora@gmail.com")
        self.assertEqual(resultado["usuario"]["nombre"], "Miguel")
        self.assertEqual(resultado["usuario"]["apellido"], "Ángel")
        self.assertEqual(resultado["usuario"]["rol"], "Operador")

        # Verificar en base de datos
        usuario_db = Usuario.query.filter_by(correo="migue.constructora@gmail.com").first()
        self.assertIsNotNone(usuario_db)
        self.assertEqual(usuario_db.rol.nombre, "Operador")
        self.assertTrue(usuario_db.estado)

    def test_autenticar_o_registrar_con_google_sin_credencial_falla(self):
        # Envío inseguro de solo email sin token firmado debe ser rechazado
        google_data = {
            "email": "inseguro@gmail.com"
        }
        with self.assertRaises(ValueError) as ctx:
            autenticar_o_registrar_con_google(google_data)
        self.assertIn("credencial válida de Google", str(ctx.exception))

    @patch("app.services.auth_service._verificar_token_google")
    def test_autenticar_o_registrar_con_google_usuario_existente(self, mock_verify):
        mock_verify.return_value = {
            "email": "ana.maria@gmail.com",
            "nombre": "Ana",
            "apellido": "María",
            "email_verified": True
        }

        # Primero registrar un usuario
        data = {
            "nombre": "Ana",
            "apellido": "María",
            "correo": "ana.maria@gmail.com",
            "contrasena": "password123"
        }
        usuario_creado = registrar_usuario(data)

        # Ahora autenticar con Google usando token verificado
        google_data = {
            "credential": "valid_token_for_ana"
        }
        resultado = autenticar_o_registrar_con_google(google_data)

        self.assertFalse(resultado["nuevo"])
        self.assertIn("token", resultado)
        self.assertEqual(resultado["usuario"]["id_usuario"], usuario_creado.id_usuario)
        self.assertEqual(resultado["usuario"]["correo"], "ana.maria@gmail.com")

    @patch("app.services.auth_service._verificar_token_google")
    def test_autenticar_o_registrar_con_google_usuario_desactivado(self, mock_verify):
        mock_verify.return_value = {
            "email": "inactivo@gmail.com",
            "nombre": "Inactivo",
            "apellido": "Test",
            "email_verified": True
        }

        data = {
            "nombre": "Inactivo",
            "apellido": "Test",
            "correo": "inactivo@gmail.com",
            "contrasena": "password123"
        }
        usuario = registrar_usuario(data)
        usuario.estado = False
        db.session.commit()

        with self.assertRaises(ValueError) as ctx:
            autenticar_o_registrar_con_google({"credential": "token_inactivo"})
        self.assertIn("desactivada", str(ctx.exception))

    def test_obtener_roles_activos(self):
        rol_inactivo = Rol(nombre="Inactivo", descripcion="No activo", estado=False)
        db.session.add(rol_inactivo)
        db.session.commit()

        roles = obtener_roles_activos()
        nombres = [r["nombre"] for r in roles]
        self.assertIn("Administrador", nombres)
        self.assertIn("Operador", nombres)
        self.assertNotIn("Inactivo", nombres)


if __name__ == "__main__":
    unittest.main()
