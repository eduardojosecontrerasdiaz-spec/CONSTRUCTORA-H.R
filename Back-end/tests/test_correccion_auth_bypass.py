import unittest
from app import create_app
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.services.auth_service import autenticar_usuario, registrar_usuario
from werkzeug.security import generate_password_hash


class TestCorreccionAuthBypass(unittest.TestCase):
    """
    Pruebas técnicas para el Punto 1:
    Eliminación definitiva de bypass de contraseñas, alias como claves,
    alias+123, búsqueda por rol genérico y verificación estricta por hash.
    """

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Asegurar roles del sistema
        self.rol_admin = Rol.query.filter_by(nombre="Administrador").first()
        if not self.rol_admin:
            self.rol_admin = Rol(nombre="Administrador", descripcion="Administrador del sistema")
            db.session.add(self.rol_admin)

        self.rol_operador = Rol.query.filter_by(nombre="Operador").first()
        if not self.rol_operador:
            self.rol_operador = Rol(nombre="Operador", descripcion="Operador")
            db.session.add(self.rol_operador)

        self.rol_ingeniero = Rol.query.filter_by(nombre="Ingeniero").first()
        if not self.rol_ingeniero:
            self.rol_ingeniero = Rol(nombre="Ingeniero", descripcion="Ingeniero de proyectos")
            db.session.add(self.rol_ingeniero)

        db.session.commit()

        # Crear usuario de prueba con correo institucional y contraseña segura
        self.correo = "carlos.mendoza@constructora-hr.com"
        self.password_valida = "C@rlosMendoza2026!#"
        self.usuario = Usuario(
            nombre="Carlos",
            apellido="Mendoza",
            correo=self.correo,
            contrasena=generate_password_hash(self.password_valida),
            id_rol=self.rol_ingeniero.id_rol,
            estado=True
        )
        db.session.add(self.usuario)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_1_usar_alias_como_contrasena_falla(self):
        """1) Usar el alias del correo ('carlos.mendoza') como contraseña es estrictamente rechazado."""
        with self.assertRaises(ValueError) as ctx:
            autenticar_usuario(self.correo, "carlos.mendoza")
        self.assertIn("inválidas", str(ctx.exception).lower())

    def test_2_usar_alias_mas_123_falla(self):
        """2) Usar alias + 123 ('carlos.mendoza123') como contraseña es estrictamente rechazado."""
        with self.assertRaises(ValueError) as ctx:
            autenticar_usuario(self.correo, "carlos.mendoza123")
        self.assertIn("inválidas", str(ctx.exception).lower())

    def test_3_ingresar_solo_nombre_de_rol_falla(self):
        """3) Ingresar solo el nombre del rol ('ingeniero', 'admin', 'operador') como identificador falla."""
        with self.assertRaises(ValueError) as ctx:
            autenticar_usuario("ingeniero", self.password_valida)
        self.assertIn("inválidas", str(ctx.exception).lower())

        with self.assertRaises(ValueError) as ctx:
            autenticar_usuario("admin", self.password_valida)
        self.assertIn("inválidas", str(ctx.exception).lower())

        with self.assertRaises(ValueError) as ctx:
            autenticar_usuario("operador", self.password_valida)
        self.assertIn("inválidas", str(ctx.exception).lower())

    def test_4_contrasena_incorrecta_siempre_rechazada(self):
        """4) Una contraseña incorrecta arbitraria siempre es rechazada sin excepciones."""
        claves_erroneas = [
            "Password123!",
            "123456",
            "c@rlosmendoza2026",
            "admin123",
            "C@rlosMendoza2026!"  # Falta el '#'
        ]
        for clave in claves_erroneas:
            with self.subTest(clave=clave):
                with self.assertRaises(ValueError) as ctx:
                    autenticar_usuario(self.correo, clave)
                self.assertIn("inválidas", str(ctx.exception).lower())

    def test_5_contrasena_valida_funciona_correctamente(self):
        """5) Una contraseña válida exacta mediante check_password_hash autentica con éxito."""
        resultado = autenticar_usuario(self.correo, self.password_valida)
        self.assertIsNotNone(resultado)
        self.assertIn("token", resultado)
        self.assertIn("usuario", resultado)
        self.assertEqual(resultado["usuario"]["correo"], self.correo)
        self.assertEqual(resultado["usuario"]["rol"], "Ingeniero")


if __name__ == "__main__":
    unittest.main()
