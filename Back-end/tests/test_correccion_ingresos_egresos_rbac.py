import unittest
from datetime import datetime, timezone
from app import create_app
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.proyecto import Proyecto
from app.models.ingreso import Ingreso
from app.models.egreso import Egreso
from app.services.auth_service import generar_token
from werkzeug.security import generate_password_hash


class TestCorreccionIngresosEgresosRBAC(unittest.TestCase):
    """
    Pruebas técnicas para el Punto 2:
    Permisos de Ingresos y Egresos con matriz de roles estricta:
    - Jefe y Administrador: acceso total a todos los proyectos.
    - Ingeniero y Supervisor: únicamente a sus proyectos asignados (403 en ajenos).
    - Operador: bloqueado de toda operación financiera (403).
    - Proyecto inexistente: retorna 404 antes de evaluar permisos ajenos.
    """

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Roles
        roles_data = ["Administrador", "Jefe", "Ingeniero", "Supervisor", "Operador"]
        self.roles = {}
        for r_nom in roles_data:
            rol = Rol.query.filter_by(nombre=r_nom).first()
            if not rol:
                rol = Rol(nombre=r_nom, descripcion=r_nom)
                db.session.add(rol)
            self.roles[r_nom] = rol
        db.session.commit()

        # Usuarios
        self.admin = self._crear_usuario("Admin", "User", "admin@constructora.com", "Administrador")
        self.jefe = self._crear_usuario("Jefe", "User", "jefe@constructora.com", "Jefe")
        self.ingeniero1 = self._crear_usuario("Ing", "Uno", "ing1@constructora.com", "Ingeniero")
        self.ingeniero2 = self._crear_usuario("Ing", "Dos", "ing2@constructora.com", "Ingeniero")
        self.supervisor = self._crear_usuario("Sup", "Uno", "sup1@constructora.com", "Supervisor")
        self.operador = self._crear_usuario("Op", "Uno", "op1@constructora.com", "Operador")

        # Proyectos
        # Proyecto 1 asignado al Ingeniero 1
        self.proyecto1 = Proyecto(
            nombre="Torre Alianza",
            descripcion="Construcción torre",
            cliente="Alianza Corp",
            id_usuario=self.ingeniero1.id_usuario,
            estado="activo",
            fecha_creacion=datetime.now(timezone.utc)
        )
        # Proyecto 2 asignado al Ingeniero 2
        self.proyecto2 = Proyecto(
            nombre="Puente Sur",
            descripcion="Puente vehicular",
            cliente="Alcaldía",
            id_usuario=self.ingeniero2.id_usuario,
            estado="activo",
            fecha_creacion=datetime.now(timezone.utc)
        )
        db.session.add(self.proyecto1)
        db.session.add(self.proyecto2)
        db.session.commit()

        # Ingreso y Egreso en Proyecto 1
        self.ingreso1 = Ingreso(
            id_proyecto=self.proyecto1.id_proyecto,
            monto=50000.0,
            concepto="Anticipo inicial",
            fecha=datetime.now(timezone.utc)
        )
        self.egreso1 = Egreso(
            id_proyecto=self.proyecto1.id_proyecto,
            monto=15000.0,
            concepto="Compra cemento",
            fecha=datetime.now(timezone.utc)
        )
        db.session.add(self.ingreso1)
        db.session.add(self.egreso1)
        db.session.commit()

    def _crear_usuario(self, nombre, apellido, correo, rol_nombre):
        u = Usuario(
            nombre=nombre,
            apellido=apellido,
            correo=correo,
            contrasena=generate_password_hash("Password123!#"),
            id_rol=self.roles[rol_nombre].id_rol,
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

    def test_admin_y_jefe_pueden_consultar_ingresos_y_egresos_de_cualquier_proyecto(self):
        """Admin y Jefe pueden consultar movimientos de todos los proyectos sin restricción."""
        for u in [self.admin, self.jefe]:
            headers = self._auth_header(u)
            # Consultar ingresos proyecto 1
            res_ing = self.client.get(f"/api/ingresos/proyecto/{self.proyecto1.id_proyecto}", headers=headers)
            self.assertEqual(res_ing.status_code, 200)

            # Consultar egresos proyecto 1
            res_egr = self.client.get(f"/api/egresos/proyecto/{self.proyecto1.id_proyecto}", headers=headers)
            self.assertEqual(res_egr.status_code, 200)

    def test_ingeniero_puede_consultar_y_registrar_en_su_proyecto_asignado(self):
        """Ingeniero 1 puede consultar y registrar en su Proyecto 1."""
        headers = self._auth_header(self.ingeniero1)
        res_ing = self.client.get(f"/api/ingresos/proyecto/{self.proyecto1.id_proyecto}", headers=headers)
        self.assertEqual(res_ing.status_code, 200)

        # Registrar ingreso en su proyecto
        data_ing = {
            "id_proyecto": self.proyecto1.id_proyecto,
            "monto": 25000.0,
            "concepto": "Hito 2",
            "fecha": "2026-03-01T10:00:00"
        }
        res_post_ing = self.client.post("/api/ingresos", json=data_ing, headers=headers)
        self.assertEqual(res_post_ing.status_code, 201)

        # Registrar egreso en su proyecto
        data_egr = {
            "id_proyecto": self.proyecto1.id_proyecto,
            "monto": 8000.0,
            "concepto": "Pago alquiler mezcladora",
            "fecha": "2026-03-02T10:00:00"
        }
        res_post_egr = self.client.post("/api/egresos", json=data_egr, headers=headers)
        self.assertEqual(res_post_egr.status_code, 201)

    def test_ingeniero_bloqueado_en_proyecto_ajeno(self):
        """Ingeniero 1 es rechazado con 403 al intentar consultar o registrar en Proyecto 2 de Ingeniero 2."""
        headers = self._auth_header(self.ingeniero1)
        # Consultar proyecto ajeno
        res_get_ing = self.client.get(f"/api/ingresos/proyecto/{self.proyecto2.id_proyecto}", headers=headers)
        self.assertEqual(res_get_ing.status_code, 403)

        res_get_egr = self.client.get(f"/api/egresos/proyecto/{self.proyecto2.id_proyecto}", headers=headers)
        self.assertEqual(res_get_egr.status_code, 403)

        # Registrar ingreso en proyecto ajeno
        data_ing = {
            "id_proyecto": self.proyecto2.id_proyecto,
            "monto": 30000.0,
            "concepto": "Intrusión financiera",
            "fecha": "2026-03-01T10:00:00"
        }
        res_post_ing = self.client.post("/api/ingresos", json=data_ing, headers=headers)
        self.assertEqual(res_post_ing.status_code, 403)

        # Registrar egreso en proyecto ajeno
        data_egr = {
            "id_proyecto": self.proyecto2.id_proyecto,
            "monto": 5000.0,
            "concepto": "Intrusión egreso",
            "fecha": "2026-03-02T10:00:00"
        }
        res_post_egr = self.client.post("/api/egresos", json=data_egr, headers=headers)
        self.assertEqual(res_post_egr.status_code, 403)

    def test_operador_bloqueado_en_rutas_financieras(self):
        """Operador no tiene acceso a operaciones financieras (403)."""
        headers = self._auth_header(self.operador)
        # Rutas por proyecto
        res_ing = self.client.get(f"/api/ingresos/proyecto/{self.proyecto1.id_proyecto}", headers=headers)
        self.assertEqual(res_ing.status_code, 403)

        res_egr = self.client.get(f"/api/egresos/proyecto/{self.proyecto1.id_proyecto}", headers=headers)
        self.assertEqual(res_egr.status_code, 403)

        # Rutas globales
        res_global_ing = self.client.get("/api/ingresos", headers=headers)
        self.assertEqual(res_global_ing.status_code, 403)

        res_global_egr = self.client.get("/api/egresos", headers=headers)
        self.assertEqual(res_global_egr.status_code, 403)

    def test_proyecto_inexistente_retorna_404(self):
        """Consultar ingresos o egresos en un proyecto inexistente (99999) devuelve 404."""
        headers = self._auth_header(self.admin)
        res_ing = self.client.get("/api/ingresos/proyecto/99999", headers=headers)
        self.assertEqual(res_ing.status_code, 404)

        res_egr = self.client.get("/api/egresos/proyecto/99999", headers=headers)
        self.assertEqual(res_egr.status_code, 404)


if __name__ == "__main__":
    unittest.main()
