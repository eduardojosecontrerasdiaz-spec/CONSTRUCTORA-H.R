import unittest
import jwt
from datetime import datetime, timezone, timedelta
from werkzeug.security import generate_password_hash

from app import create_app
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto
from app.services.auth_service import generar_token


class TestSeguridadAutenticacion(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "super_secret_key_for_security_test_suite_2026"
        })
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Roles
        self.rol_jefe = Rol(nombre="Jefe", descripcion="Administración General", estado=True)
        self.rol_admin = Rol(nombre="Administrador", descripcion="Administrador del sistema", estado=True)
        self.rol_supervisor = Rol(nombre="Supervisor", descripcion="Supervisión técnica de proyectos", estado=True)
        self.rol_operador = Rol(nombre="Operador", descripcion="Consulta básica", estado=True)
        db.session.add_all([self.rol_jefe, self.rol_admin, self.rol_supervisor, self.rol_operador])
        db.session.flush()

        # Usuarios
        self.user_jefe = Usuario(
            id_rol=self.rol_jefe.id_rol,
            nombre="Carlos",
            apellido="Jefe",
            correo="jefe@test.com",
            contrasena=generate_password_hash("pass123"),
            estado=True
        )
        self.user_supervisor = Usuario(
            id_rol=self.rol_supervisor.id_rol,
            nombre="Sergio",
            apellido="Supervisor",
            correo="supervisor@test.com",
            contrasena=generate_password_hash("pass123"),
            estado=True
        )
        self.user_operador = Usuario(
            id_rol=self.rol_operador.id_rol,
            nombre="Omar",
            apellido="Operador",
            correo="operador@test.com",
            contrasena=generate_password_hash("pass123"),
            estado=True
        )
        self.user_inactivo = Usuario(
            id_rol=self.rol_supervisor.id_rol,
            nombre="Ivan",
            apellido="Inactivo",
            correo="inactivo@test.com",
            contrasena=generate_password_hash("pass123"),
            estado=False
        )
        db.session.add_all([self.user_jefe, self.user_supervisor, self.user_operador, self.user_inactivo])
        db.session.flush()

        # Cliente y proyecto
        self.cliente = Cliente(
            id_usuario=self.user_jefe.id_usuario,
            nombre="Cliente Corporativo",
            numero_documento="900998877",
            tipo_documento="NIT",
            estado="activo"
        )
        db.session.add(self.cliente)
        db.session.flush()

        self.proyecto_jefe = Proyecto(
            id_usuario=self.user_jefe.id_usuario,
            id_cliente=self.cliente.id_cliente,
            nombre="Proyecto Privado Jefe",
            cliente=self.cliente.nombre,
            estado="activo"
        )
        db.session.add(self.proyecto_jefe)
        db.session.commit()

        # Tokens
        self.token_jefe = generar_token(self.user_jefe)
        self.token_supervisor = generar_token(self.user_supervisor)
        self.token_operador = generar_token(self.user_operador)
        self.token_inactivo = generar_token(self.user_inactivo)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_sin_token_retorna_401(self):
        resp = self.client.get("/api/clientes")
        self.assertEqual(resp.status_code, 401)
        self.assertIn("token de autenticación faltante", resp.get_json()["error"].lower())

    def test_token_invalido_retorna_401(self):
        headers = {"Authorization": "Bearer token_completamente_invalido_o_falso"}
        resp = self.client.get("/api/clientes", headers=headers)
        self.assertEqual(resp.status_code, 401)
        self.assertIn("inválido", resp.get_json()["error"].lower())

    def test_token_vencido_retorna_401(self):
        expiracion_pasada = datetime.now(timezone.utc) - timedelta(days=2)
        payload = {
            "id_usuario": self.user_jefe.id_usuario,
            "correo": self.user_jefe.correo,
            "exp": expiracion_pasada
        }
        token_expirado = jwt.encode(payload, "super_secret_key_for_security_test_suite_2026", algorithm="HS256")
        headers = {"Authorization": f"Bearer {token_expirado}"}

        resp = self.client.get("/api/clientes", headers=headers)
        self.assertEqual(resp.status_code, 401)
        self.assertIn("expirado", resp.get_json()["error"].lower())

    def test_usuario_inexistente_retorna_401(self):
        payload = {
            "id_usuario": 999999,
            "correo": "inexistente@test.com",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1)
        }
        token_fantasma = jwt.encode(payload, "super_secret_key_for_security_test_suite_2026", algorithm="HS256")
        headers = {"Authorization": f"Bearer {token_fantasma}"}

        resp = self.client.get("/api/clientes", headers=headers)
        self.assertEqual(resp.status_code, 401)
        self.assertIn("no encontrado", resp.get_json()["error"].lower())

    def test_usuario_inactivo_retorna_401(self):
        headers = {"Authorization": f"Bearer {self.token_inactivo}"}
        resp = self.client.get("/api/clientes", headers=headers)
        self.assertEqual(resp.status_code, 401)
        self.assertIn("inactiva", resp.get_json()["error"].lower())

    def test_usuario_sin_permisos_retorna_403(self):
        # Operador no tiene permisos para eliminar clientes (solo Administrador/Jefe)
        headers = {"Authorization": f"Bearer {self.token_operador}"}
        resp = self.client.delete(f"/api/clientes/{self.cliente.id_cliente}", headers=headers)
        self.assertEqual(resp.status_code, 403)
        self.assertIn("acceso denegado", resp.get_json()["error"].lower())

    def test_acceso_autorizado_jefe(self):
        headers = {"Authorization": f"Bearer {self.token_jefe}"}
        resp = self.client.get("/api/proyectos", headers=headers)
        self.assertEqual(resp.status_code, 200)

    def test_supervisor_acceso_proyecto_ajeno_denegado(self):
        # Supervisor no debe poder consultar ni modificar proyectos que no tiene asignados
        headers = {"Authorization": f"Bearer {self.token_supervisor}"}
        resp = self.client.get(f"/api/proyectos/{self.proyecto_jefe.id_proyecto}", headers=headers)
        self.assertEqual(resp.status_code, 403)
        self.assertIn("no tiene autorización", resp.get_json()["error"].lower())


if __name__ == "__main__":
    unittest.main()
