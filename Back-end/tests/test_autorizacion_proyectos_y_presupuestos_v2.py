import unittest
from decimal import Decimal
from flask import g
import jwt

from app import create_app
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto
from app.models.material import Material
from app.models.presupuesto import Presupuesto
from app.services.proyecto_service import (
    crear_proyecto,
    actualizar_proyecto,
    desactivar_proyecto,
)
from app.services.presupuesto_service import (
    crear_presupuesto,
    agregar_detalle_presupuesto,
    actualizar_estado_presupuesto,
    obtener_pdf_presupuesto,
)


class TestAutorizacionProyectosYPresupuestosV2(unittest.TestCase):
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
        self.rol_jefe = Rol(nombre="Jefe", descripcion="Jefe", estado=True)
        self.rol_sup = Rol(nombre="Supervisor", descripcion="Supervisor", estado=True)
        self.rol_ing = Rol(nombre="Ingeniero", descripcion="Ingeniero", estado=True)
        self.rol_op = Rol(nombre="Operador", descripcion="Operador", estado=True)
        db.session.add_all([self.rol_admin, self.rol_jefe, self.rol_sup, self.rol_ing, self.rol_op])
        db.session.commit()

        # Usuarios
        self.admin = Usuario(nombre="Admin", apellido="User", correo="admin@test.com", contrasena="hash", id_rol=self.rol_admin.id_rol, estado=True)
        self.sup1 = Usuario(nombre="Supervisor1", apellido="User", correo="sup1@test.com", contrasena="hash", id_rol=self.rol_sup.id_rol, estado=True)
        self.sup2 = Usuario(nombre="Supervisor2", apellido="User", correo="sup2@test.com", contrasena="hash", id_rol=self.rol_sup.id_rol, estado=True)
        self.ing = Usuario(nombre="Ingeniero1", apellido="User", correo="ing1@test.com", contrasena="hash", id_rol=self.rol_ing.id_rol, estado=True)
        self.op = Usuario(nombre="Operador1", apellido="User", correo="op1@test.com", contrasena="hash", id_rol=self.rol_op.id_rol, estado=True)
        db.session.add_all([self.admin, self.sup1, self.sup2, self.ing, self.op])
        db.session.commit()

        # Cliente
        self.cliente = Cliente(nombre="Constructora Sol", tipo_documento="NIT", numero_documento="900123456", telefono="3001234567", estado="activo")
        db.session.add(self.cliente)
        db.session.commit()

        # Material
        self.material = Material(nombre="Cemento Tipo 1", unidad_medida="Bolsa 50kg", precio_material=Decimal("35000.00"), estado=True)
        db.session.add(self.material)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def _headers(self, usuario):
        token = jwt.encode({"id_usuario": usuario.id_usuario}, self.secret, algorithm="HS256")
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def test_supervisor_no_puede_asignar_otro_usuario_al_crear_proyecto(self):
        """5. Supervisor/Ingeniero no puede asignar id_usuario ajeno al crear proyecto."""
        # Sup1 intenta crear proyecto asignando a Sup2 -> Debe ser rechazado con 403
        res = self.client.post("/api/proyectos", headers=self._headers(self.sup1), json={
            "nombre": "Torre Central",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.sup2.id_usuario,
            "ubicacion": "Bogotá",
            "area_m2": 250.0
        })
        self.assertEqual(res.status_code, 403)
        self.assertIn("autorización", res.get_json()["error"].lower())

    def test_supervisor_no_puede_cambiar_responsable_de_proyecto(self):
        """6. Supervisor no puede cambiar el responsable de su proyecto."""
        proy = crear_proyecto({
            "nombre": "Proyecto Propio",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.sup1.id_usuario,
        }, usuario_autenticado=self.sup1)

        # Intento de transferir a sup2 -> Rechazado con 403
        res = self.client.put(f"/api/proyectos/{proy.id_proyecto}", headers=self._headers(self.sup1), json={
            "id_usuario": self.sup2.id_usuario
        })
        self.assertEqual(res.status_code, 403)
        self.assertIn("transferir", res.get_json()["error"].lower())

    def test_supervisor_no_puede_consultar_editar_ni_desactivar_proyecto_ajeno(self):
        """7. Supervisor no puede consultar, editar ni desactivar proyecto de otro usuario."""
        proy_sup2 = crear_proyecto({
            "nombre": "Proyecto Privado Sup2",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.sup2.id_usuario,
        }, usuario_autenticado=self.sup2)

        # 1. Consulta individual
        res_get = self.client.get(f"/api/proyectos/{proy_sup2.id_proyecto}", headers=self._headers(self.sup1))
        self.assertEqual(res_get.status_code, 403)

        # 2. Edición
        res_put = self.client.put(f"/api/proyectos/{proy_sup2.id_proyecto}", headers=self._headers(self.sup1), json={
            "nombre": "Intento de Edición Ajena"
        })
        self.assertEqual(res_put.status_code, 403)

        # 3. Desactivación
        res_patch = self.client.patch(f"/api/proyectos/{proy_sup2.id_proyecto}/desactivar", headers=self._headers(self.sup1))
        self.assertEqual(res_patch.status_code, 403)

    def test_ingeniero_recibe_mismas_restricciones_que_supervisor(self):
        """El rol Ingeniero recibe exactamente las mismas restricciones de aislamiento por proyecto."""
        proy_sup1 = crear_proyecto({
            "nombre": "Proyecto de Supervisor 1",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.sup1.id_usuario,
        }, usuario_autenticado=self.sup1)

        # Ingeniero intenta modificar proyecto de sup1
        res = self.client.put(f"/api/proyectos/{proy_sup1.id_proyecto}", headers=self._headers(self.ing), json={
            "nombre": "Ingeniero Modificando Proyecto Ajeno"
        })
        self.assertEqual(res.status_code, 403)

    def test_bloqueo_agregado_detalle_a_presupuesto_aprobado_o_archivado(self):
        """8. Bloqueo de agregado de partidas/detalles a presupuesto aprobado o archivado."""
        proy = crear_proyecto({
            "nombre": "Proyecto Edificio Norte",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.admin.id_usuario,
        }, usuario_autenticado=self.admin)

        presupuesto = crear_presupuesto({"id_proyecto": proy.id_proyecto, "categoria": "Estructura"})

        # Agregar partida en estado borrador -> exitoso
        detalle = agregar_detalle_presupuesto(presupuesto.id_presupuesto, {
            "id_material": self.material.id_material,
            "cantidad": "10.0"
        })
        self.assertIsNotNone(detalle.id_detalle)

        # Cambiar a pendiente y luego aprobado
        actualizar_estado_presupuesto(presupuesto.id_presupuesto, "pendiente")
        actualizar_estado_presupuesto(presupuesto.id_presupuesto, "aprobado")

        # Intentar agregar detalle en presupuesto aprobado debe fallar
        with self.assertRaises(ValueError) as ctx:
            agregar_detalle_presupuesto(presupuesto.id_presupuesto, {
                "id_material": self.material.id_material,
                "cantidad": "5.0"
            })
        self.assertIn("aprobado", str(ctx.exception).lower())

        # Vía API
        res = self.client.post(
            f"/api/presupuestos/{presupuesto.id_presupuesto}/detalles",
            headers=self._headers(self.admin),
            json={"id_material": self.material.id_material, "cantidad": 5.0}
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("aprobado", res.get_json()["error"].lower())

    def test_modificacion_presupuesto_de_proyecto_ajeno_bloqueada(self):
        """9. Modificación de presupuestos de proyectos ajenos por Supervisor o Ingeniero."""
        proy_sup2 = crear_proyecto({
            "nombre": "Proyecto Sup2 Obra",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.sup2.id_usuario,
        }, usuario_autenticado=self.sup2)

        presupuesto_sup2 = crear_presupuesto({"id_proyecto": proy_sup2.id_proyecto, "categoria": "Cimentación"})

        # Sup1 intenta consultar presupuesto de Sup2
        res_get = self.client.get(
            f"/api/presupuestos/{presupuesto_sup2.id_presupuesto}",
            headers=self._headers(self.sup1)
        )
        self.assertEqual(res_get.status_code, 403)

        # Sup1 intenta agregar partida al presupuesto de Sup2
        res_post = self.client.post(
            f"/api/presupuestos/{presupuesto_sup2.id_presupuesto}/detalles",
            headers=self._headers(self.sup1),
            json={"id_material": self.material.id_material, "cantidad": 10.0}
        )
        self.assertEqual(res_post.status_code, 403)

    def test_transiciones_estado_presupuesto_y_motivo_rechazo(self):
        """10 y 11. Presupuesto aprobado no puede revertirse a borrador, y rechazo exige motivo."""
        proy = crear_proyecto({
            "nombre": "Proyecto Estados",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.admin.id_usuario,
        }, usuario_autenticado=self.admin)
        pres = crear_presupuesto({"id_proyecto": proy.id_proyecto, "categoria": "General"})

        # Transición válida: borrador -> pendiente
        actualizar_estado_presupuesto(pres.id_presupuesto, "pendiente")

        # Rechazo sin motivo debe fallar
        with self.assertRaises(ValueError) as ctx_rechazo:
            actualizar_estado_presupuesto(pres.id_presupuesto, "rechazado", motivo_rechazo=None)
        self.assertIn("motivo de rechazo", str(ctx_rechazo.exception).lower())

        # Rechazo con motivo -> exitoso
        actualizar_estado_presupuesto(pres.id_presupuesto, "rechazado", motivo_rechazo="Precios muy elevados")
        self.assertEqual(pres.estado, "rechazado")
        self.assertEqual(pres.motivo_rechazo, "Precios muy elevados")

        # Transición: rechazado -> borrador -> pendiente -> aprobado
        actualizar_estado_presupuesto(pres.id_presupuesto, "borrador")
        actualizar_estado_presupuesto(pres.id_presupuesto, "pendiente")
        actualizar_estado_presupuesto(pres.id_presupuesto, "aprobado")

        # Intento de revertir aprobado a borrador -> DEBE FALLAR
        with self.assertRaises(ValueError) as ctx_rev:
            actualizar_estado_presupuesto(pres.id_presupuesto, "borrador")
        self.assertIn("no puede revertirse", str(ctx_rev.exception).lower())

    def test_generacion_pdf_presupuesto_rf18(self):
        """Exportación formal a PDF nativo sin dependencias externas (RF18)."""
        proy = crear_proyecto({
            "nombre": "Hospital San Juan",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.admin.id_usuario,
        }, usuario_autenticado=self.admin)
        pres = crear_presupuesto({"id_proyecto": proy.id_proyecto, "categoria": "Obras Hidráulicas"})
        agregar_detalle_presupuesto(pres.id_presupuesto, {
            "id_material": self.material.id_material,
            "cantidad": "150.0"
        })

        # Vía servicio
        pdf_bytes = obtener_pdf_presupuesto(pres.id_presupuesto)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        self.assertTrue(pdf_bytes.endswith(b"%%EOF\n"))

        # Vía endpoint HTTP
        res = self.client.get(f"/api/presupuestos/{pres.id_presupuesto}/pdf", headers=self._headers(self.admin))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.content_type, "application/pdf")
        self.assertTrue(res.data.startswith(b"%PDF-1.4"))


if __name__ == "__main__":
    unittest.main()
