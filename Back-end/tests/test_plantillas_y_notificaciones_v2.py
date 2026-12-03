import unittest
from decimal import Decimal
import jwt

from app import create_app
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.material import Material
from app.models.plantilla import Plantilla
from app.models.detalle_plantilla import DetallePlantilla
from app.models.notificacion import Notificacion
from app.services.plantilla_service import (
    crear_plantilla,
    obtener_plantilla_por_id,
    actualizar_plantilla,
    cambiar_estado_plantilla,
    agregar_o_actualizar_detalle_plantilla,
    eliminar_detalle_plantilla,
)
from app.services.notificacion_service import (
    crear_notificacion,
    listar_notificaciones,
    marcar_como_leida,
    contar_no_leidas,
)


class TestPlantillasYNotificacionesV2(unittest.TestCase):
    def setUp(self):
        self.secret = "a_very_secure_and_long_secret_key_for_v2_suite_2026"
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": self.secret
        })
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Roles
        self.rol_admin = Rol(nombre="Administrador", descripcion="Admin", estado=True)
        self.rol_op = Rol(nombre="Operador", descripcion="Operador", estado=True)
        db.session.add_all([self.rol_admin, self.rol_op])
        db.session.commit()

        # Usuarios
        self.admin = Usuario(nombre="Admin", apellido="User", correo="admin@test.com", contrasena="hash", id_rol=self.rol_admin.id_rol, estado=True)
        self.op1 = Usuario(nombre="Operador1", apellido="User", correo="op1@test.com", contrasena="hash", id_rol=self.rol_op.id_rol, estado=True)
        self.op2 = Usuario(nombre="Operador2", apellido="User", correo="op2@test.com", contrasena="hash", id_rol=self.rol_op.id_rol, estado=True)
        db.session.add_all([self.admin, self.op1, self.op2])
        db.session.commit()

        # Materiales
        self.mat1 = Material(nombre="Ladrillo Tolete", unidad_medida="UND", precio_material=Decimal("1200.00"), estado=True)
        self.mat2 = Material(nombre="Mortero Listo", unidad_medida="Bolsa", precio_material=Decimal("25000.00"), estado=True)
        db.session.add_all([self.mat1, self.mat2])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def _headers(self, usuario):
        token = jwt.encode({"id_usuario": usuario.id_usuario}, self.secret, algorithm="HS256")
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def test_crud_completo_plantillas_rf10(self):
        """17. CRUD completo de plantillas por m²."""
        # 1. Crear plantilla con detalle
        p = crear_plantilla({
            "nombre": "Muro en Bloque No. 5 (por m²)",
            "descripcion": "Rendimiento estándar para muros divisorios",
            "detalles": [
                {"id_material": self.mat1.id_material, "cantidad": "38.0000", "precio_unitario": "1200.00"}
            ]
        }, id_usuario=self.admin.id_usuario)

        self.assertIsNotNone(p.id_plantilla)
        self.assertEqual(len(p.detalles), 1)

        # 2. Consultar plantilla
        p_consultada = obtener_plantilla_por_id(p.id_plantilla)
        self.assertEqual(p_consultada.nombre, "Muro en Bloque No. 5 (por m²)")

        # 3. Actualizar metadatos
        actualizar_plantilla(p.id_plantilla, {"descripcion": "Descripción actualizada"})
        self.assertEqual(p.descripcion, "Descripción actualizada")

        # 4. Desactivar y activar
        cambiar_estado_plantilla(p.id_plantilla, False)
        self.assertFalse(p.estado)
        cambiar_estado_plantilla(p.id_plantilla, True)
        self.assertTrue(p.estado)

        # 5. Agregar segundo detalle
        d2 = agregar_o_actualizar_detalle_plantilla(p.id_plantilla, {
            "id_material": self.mat2.id_material,
            "cantidad": "0.2500"
        })
        self.assertIsNotNone(d2.id_detalle_plantilla)
        self.assertEqual(len(p.detalles), 2)

        # 6. Eliminar detalle
        eliminar_detalle_plantilla(p.id_plantilla, d2.id_detalle_plantilla)
        self.assertEqual(len(p.detalles), 1)

    def test_plantillas_mutaciones_restringidas_a_admin(self):
        """Mutaciones de plantillas denegadas a Operador."""
        # Operador intenta crear plantilla vía HTTP
        res = self.client.post("/api/plantillas", headers=self._headers(self.op1), json={
            "nombre": "Plantilla Operador Prohibida"
        })
        self.assertEqual(res.status_code, 403)

    def test_notificaciones_y_aislamiento_entre_usuarios_rf13(self):
        """18. Notificaciones de usuario: Creación, consulta, marcado de lectura y aislamiento estricto."""
        # Crear 2 notificaciones para op1 y 1 para op2
        n1 = crear_notificacion(self.op1.id_usuario, "alerta", "Presupuesto aprobado", "sistema")
        n2 = crear_notificacion(self.op1.id_usuario, "info", "Nuevo proyecto asignado", "sistema")
        n3 = crear_notificacion(self.op2.id_usuario, "alerta", "Notificación privada de op2", "sistema")

        # Conteo de no leídas para op1
        self.assertEqual(contar_no_leidas(self.op1.id_usuario), 2)
        self.assertEqual(contar_no_leidas(self.op2.id_usuario), 1)

        # Listado vía API para op1: Solo debe ver sus 2 notificaciones, NUNCA la de op2
        res_list = self.client.get("/api/notificaciones", headers=self._headers(self.op1))
        self.assertEqual(res_list.status_code, 200)
        items = res_list.get_json()
        self.assertEqual(len(items), 2)
        ids = [it["id_notificacion"] for it in items]
        self.assertIn(n1.id_notificacion, ids)
        self.assertIn(n2.id_notificacion, ids)
        self.assertNotIn(n3.id_notificacion, ids)

        # Aislamiento: op1 intenta consultar la notificación de op2 directamente por ID
        res_ajena = self.client.get(f"/api/notificaciones/{n3.id_notificacion}", headers=self._headers(self.op1))
        self.assertEqual(res_ajena.status_code, 403)

        # Marcar como leída
        res_leer = self.client.post(f"/api/notificaciones/{n1.id_notificacion}/leer", headers=self._headers(self.op1))
        self.assertEqual(res_leer.status_code, 200)
        self.assertTrue(res_leer.get_json()["leida"])

        # Nuevo conteo de no leídas para op1 debe ser 1
        self.assertEqual(contar_no_leidas(self.op1.id_usuario), 1)


if __name__ == "__main__":
    unittest.main()
