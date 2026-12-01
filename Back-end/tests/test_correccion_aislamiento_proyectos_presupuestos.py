import unittest
from datetime import datetime, timezone
import jwt
from app import create_app
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.proyecto import Proyecto
from app.models.presupuesto import Presupuesto
from app.services.auth_service import generar_token
from werkzeug.security import generate_password_hash


class TestCorreccionAislamientoProyectosPresupuestos(unittest.TestCase):
    """
    Pruebas técnicas para el Punto 3:
    Aislamiento estricto de proyectos y presupuestos por matriz de roles.
    Denegación por defecto (403) ante ausencia de rol válido o rol desconocido.
    """

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Roles
        for r_nom in ["Administrador", "Jefe", "Ingeniero", "Supervisor", "Operador"]:
            rol = Rol.query.filter_by(nombre=r_nom).first()
            if not rol:
                rol = Rol(nombre=r_nom, descripcion=r_nom)
                db.session.add(rol)
        db.session.commit()

        # Crear usuarios
        self.admin = self._crear_usuario("Admin", "admin_iso@constructora.com", "Administrador")
        self.ing1 = self._crear_usuario("Ingeniero 1", "ing1_iso@constructora.com", "Ingeniero")
        self.ing2 = self._crear_usuario("Ingeniero 2", "ing2_iso@constructora.com", "Ingeniero")
        self.operador = self._crear_usuario("Operador", "op_iso@constructora.com", "Operador")

        # Proyectos
        # Proyecto A del Ingeniero 1
        self.proy_a = Proyecto(
            nombre="Proyecto Alfa",
            descripcion="Desc A",
            cliente="Cliente A",
            id_usuario=self.ing1.id_usuario,
            estado="activo",
            fecha_creacion=datetime.now(timezone.utc)
        )
        # Proyecto B del Ingeniero 2
        self.proy_b = Proyecto(
            nombre="Proyecto Beta",
            descripcion="Desc B",
            cliente="Cliente B",
            id_usuario=self.ing2.id_usuario,
            estado="activo",
            fecha_creacion=datetime.now(timezone.utc)
        )
        db.session.add(self.proy_a)
        db.session.add(self.proy_b)
        db.session.commit()

        # Presupuestos
        self.pres_a = Presupuesto(
            id_proyecto=self.proy_a.id_proyecto,
            monto_total=100000.0,
            categoria="Obra Civil",
            estado="aprobado",
            fecha=datetime.now(timezone.utc)
        )
        self.pres_b = Presupuesto(
            id_proyecto=self.proy_b.id_proyecto,
            monto_total=200000.0,
            categoria="Instalaciones",
            estado="borrador",
            fecha=datetime.now(timezone.utc)
        )
        db.session.add(self.pres_a)
        db.session.add(self.pres_b)
        db.session.commit()

    def _crear_usuario(self, nombre, correo, rol_nombre):
        rol = Rol.query.filter_by(nombre=rol_nombre).first()
        u = Usuario(
            nombre=nombre,
            apellido="Test",
            correo=correo,
            contrasena=generate_password_hash("Password123!#"),
            id_rol=rol.id_rol,
            estado=True
        )
        db.session.add(u)
        db.session.commit()
        return u

    def _auth_header(self, usuario):
        token = generar_token(usuario)
        return {"Authorization": f"Bearer {token}"}

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_admin_recibe_todos_los_proyectos_y_presupuestos(self):
        """Administrador lista todos los proyectos (2) y todos los presupuestos globales (2)."""
        headers = self._auth_header(self.admin)
        res_p = self.client.get("/api/proyectos", headers=headers)
        self.assertEqual(res_p.status_code, 200)
        proyectos = res_p.get_json() if isinstance(res_p.get_json(), list) else res_p.get_json().get("proyectos", [])
        self.assertEqual(len(proyectos), 2)

        res_b = self.client.get("/api/presupuestos", headers=headers)
        self.assertEqual(res_b.status_code, 200)
        presupuestos = res_b.get_json() if isinstance(res_b.get_json(), list) else res_b.get_json().get("presupuestos", [])
        self.assertEqual(len(presupuestos), 2)

    def test_ingeniero_solo_recibe_sus_proyectos_y_presupuestos(self):
        """Ingeniero 1 únicamente visualiza sus proyectos y presupuestos asignados (1), no los ajenos."""
        headers = self._auth_header(self.ing1)
        res_p = self.client.get("/api/proyectos", headers=headers)
        self.assertEqual(res_p.status_code, 200)
        proyectos = res_p.get_json() if isinstance(res_p.get_json(), list) else res_p.get_json().get("proyectos", [])
        self.assertEqual(len(proyectos), 1)
        self.assertEqual(proyectos[0]["nombre"], "Proyecto Alfa")

        res_b = self.client.get("/api/presupuestos", headers=headers)
        self.assertEqual(res_b.status_code, 200)
        presupuestos = res_b.get_json() if isinstance(res_b.get_json(), list) else res_b.get_json().get("presupuestos", [])
        self.assertEqual(len(presupuestos), 1)
        self.assertEqual(presupuestos[0]["id_presupuesto"], self.pres_a.id_presupuesto)

    def test_operador_no_obtiene_todos_los_proyectos_ni_presupuestos_globales(self):
        """Operador no tiene proyectos propios asignados y por tanto no ve proyectos de terceros."""
        headers = self._auth_header(self.operador)
        res_p = self.client.get("/api/proyectos", headers=headers)
        self.assertEqual(res_p.status_code, 200)
        proyectos = res_p.get_json() if isinstance(res_p.get_json(), list) else res_p.get_json().get("proyectos", [])
        self.assertEqual(len(proyectos), 0)

        # En presupuestos no debe ver ningún presupuesto ajeno
        res_b = self.client.get("/api/presupuestos", headers=headers)
        self.assertEqual(res_b.status_code, 200)
        presupuestos = res_b.get_json() if isinstance(res_b.get_json(), list) else res_b.get_json().get("presupuestos", [])
        self.assertEqual(len(presupuestos), 0)

    def test_denegacion_por_defecto_rol_inexistente_o_invalido(self):
        """Un token firmado con rol inexistente o desconocido sufre denegación por defecto (403)."""
        secret = self.app.config.get("SECRET_KEY") or "clave_secreta_para_pruebas_de_aislamiento_2026_min_32"
        # Token con rol 'Fantasma'
        token_fantasma = jwt.encode(
            {"id_usuario": self.admin.id_usuario, "rol": "Fantasma"},
            secret,
            algorithm="HS256"
        )
        headers = {"Authorization": f"Bearer {token_fantasma}"}

        res_p = self.client.get("/api/proyectos", headers=headers)
        self.assertEqual(res_p.status_code, 403)

        res_b = self.client.get("/api/presupuestos", headers=headers)
        self.assertEqual(res_b.status_code, 403)

    def test_denegacion_por_defecto_rol_ausente_en_token(self):
        """Un token sin campo 'rol' o con rol vacío es denegado por defecto con 403 (nunca conceder permisos)."""
        secret = self.app.config.get("SECRET_KEY") or "clave_secreta_para_pruebas_de_aislamiento_2026_min_32"
        token_sin_rol = jwt.encode(
            {"id_usuario": self.admin.id_usuario, "rol": ""},
            secret,
            algorithm="HS256"
        )
        headers = {"Authorization": f"Bearer {token_sin_rol}"}

        res_p = self.client.get("/api/proyectos", headers=headers)
        self.assertEqual(res_p.status_code, 403)

        res_b = self.client.get("/api/presupuestos", headers=headers)
        self.assertEqual(res_b.status_code, 403)

    def test_peticion_sin_token_devuelve_401(self):
        """Cualquier petición sin encabezado Authorization devuelve 401."""
        res_p = self.client.get("/api/proyectos")
        self.assertEqual(res_p.status_code, 401)

        res_b = self.client.get("/api/presupuestos")
        self.assertEqual(res_b.status_code, 401)


if __name__ == "__main__":
    unittest.main()
