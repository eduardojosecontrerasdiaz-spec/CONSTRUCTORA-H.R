import unittest
from decimal import Decimal
from datetime import datetime, timezone

from app import create_app
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.proyecto import Proyecto
from app.models.material import Material
from app.models.plantilla import Plantilla
from app.models.detalle_plantilla import DetallePlantilla
from app.models.presupuesto import Presupuesto
from app.services.calculo_service import (
    calcular_materiales_por_area,
    guardar_presupuesto_calculado
)
from app.services.auth_service import generar_token


class TestCalculoService(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })
        self.client = self.app.test_client()

        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Rol y Usuario
        rol = Rol(nombre="Admin", descripcion="Admin", estado=True)
        db.session.add(rol)
        db.session.flush()

        self.usuario = Usuario(
            id_rol=rol.id_rol,
            nombre="Juan",
            apellido="Admin",
            correo="juan@test.com",
            contrasena="hash",
            estado=True
        )
        db.session.add(self.usuario)
        db.session.flush()

        # Materiales
        self.cemento = Material(
            nombre="Cemento Gris Tipo I 50kg",
            unidad_medida="BOLSA",
            precio_material=Decimal("34900.00"),
            estado=True
        )
        self.arena = Material(
            nombre="Arena Gruesa m3",
            unidad_medida="M3",
            precio_material=Decimal("85000.00"),
            estado=True
        )
        self.varilla = Material(
            nombre="Varilla de Acero 1/2 pulgada x 9m",
            unidad_medida="VARILLA",
            precio_material=Decimal("52000.00"),
            estado=True
        )
        db.session.add_all([self.cemento, self.arena, self.varilla])
        db.session.flush()

        # Plantilla
        self.plantilla = Plantilla(
            id_usuario=self.usuario.id_usuario,
            nombre="Plantilla Albañilería Test",
            descripcion="Plantilla de prueba",
            estado=True
        )
        db.session.add(self.plantilla)
        db.session.flush()

        # Detalle de plantilla:
        # Cemento: 0.25 bolsa/m2
        # Arena: 0.025 m3/m2
        det1 = DetallePlantilla(
            id_plantilla=self.plantilla.id_plantilla,
            id_material=self.cemento.id_material,
            cantidad=Decimal("0.25"),
            precio_unitario=Decimal("34900.00"),
            subtotal=Decimal("8725.00")
        )
        det2 = DetallePlantilla(
            id_plantilla=self.plantilla.id_plantilla,
            id_material=self.arena.id_material,
            cantidad=Decimal("0.025"),
            precio_unitario=Decimal("85000.00"),
            subtotal=Decimal("2125.00")
        )
        db.session.add_all([det1, det2])

        # Proyecto con area_m2
        self.proyecto = Proyecto(
            id_usuario=self.usuario.id_usuario,
            nombre="Edificio Altamira",
            cliente="Constructora Alpha",
            ubicacion="Calle 100",
            area_m2=Decimal("100.00"),
            estado="activo"
        )
        db.session.add(self.proyecto)
        db.session.commit()
        self.token = generar_token(self.usuario)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_calculo_normal_con_desperdicio_y_redondeo(self):
        """Para 50 m2 con 5% de desperdicio:
           Cemento (BOLSA, discreto): 50 * 0.25 = 12.5. Con 5% -> 13.125. Redondeo ceil -> 14.
           Arena (M3, continuo): 50 * 0.025 = 1.25. Con 5% -> 1.3125 -> 1.31.
        """
        resultado = calcular_materiales_por_area(
            area_m2=50,
            id_plantilla=self.plantilla.id_plantilla,
            desperdicio_pct=5.0
        )

        self.assertEqual(resultado["area_m2"], 50.0)
        self.assertEqual(resultado["porcentaje_desperdicio"], 5.0)
        self.assertEqual(len(resultado["materiales"]), 2)

        cemento_res = next(m for m in resultado["materiales"] if m["id_material"] == self.cemento.id_material)
        self.assertEqual(cemento_res["cantidad_sugerida"], 14.0)
        self.assertEqual(cemento_res["precio_unitario"], 34900.0)
        self.assertEqual(cemento_res["subtotal"], 14.0 * 34900.0)

        arena_res = next(m for m in resultado["materiales"] if m["id_material"] == self.arena.id_material)
        self.assertEqual(arena_res["cantidad_sugerida"], 1.31)
        self.assertEqual(arena_res["subtotal"], round(1.31 * 85000.0, 2))

        total_esperado = cemento_res["subtotal"] + arena_res["subtotal"]
        self.assertAlmostEqual(resultado["total_estimado"], total_esperado, places=2)

    def test_area_invalida(self):
        with self.assertRaises(ValueError) as ctx:
            calcular_materiales_por_area(area_m2=0, id_plantilla=self.plantilla.id_plantilla)
        self.assertIn("mayor a cero", str(ctx.exception))

        with self.assertRaises(ValueError) as ctx:
            calcular_materiales_por_area(area_m2=-15, id_plantilla=self.plantilla.id_plantilla)
        self.assertIn("mayor a cero", str(ctx.exception))

    def test_desperdicio_negativo(self):
        with self.assertRaises(ValueError) as ctx:
            calcular_materiales_por_area(area_m2=10, id_plantilla=self.plantilla.id_plantilla, desperdicio_pct=-2)
        self.assertIn("no puede ser negativo", str(ctx.exception))

    def test_plantilla_inexistente(self):
        with self.assertRaises(ValueError) as ctx:
            calcular_materiales_por_area(area_m2=20, id_plantilla=9999)
        self.assertIn("no fue encontrada", str(ctx.exception))

    def test_material_sin_precio_lanza_excepcion(self):
        # Crear material con precio 0 o nulo
        mat_sin_precio = Material(
            nombre="Piedra sin precio",
            unidad_medida="M3",
            precio_material=Decimal("0.00"),
            estado=True
        )
        db.session.add(mat_sin_precio)
        db.session.flush()

        plantilla_vacia = Plantilla(
            id_usuario=self.usuario.id_usuario,
            nombre="Plantilla Error Precio",
            estado=True
        )
        db.session.add(plantilla_vacia)
        db.session.flush()

        det = DetallePlantilla(
            id_plantilla=plantilla_vacia.id_plantilla,
            id_material=mat_sin_precio.id_material,
            cantidad=Decimal("1.0"),
            precio_unitario=Decimal("0.00"),
            subtotal=Decimal("0.00")
        )
        db.session.add(det)
        db.session.commit()

        with self.assertRaises(ValueError) as ctx:
            calcular_materiales_por_area(area_m2=10, id_plantilla=plantilla_vacia.id_plantilla)
        self.assertIn("no tiene un precio unitario configurado o válido", str(ctx.exception).lower())

    def test_guardar_presupuesto_calculado(self):
        items = [
            {"id_material": self.cemento.id_material, "cantidad_sugerida": 20, "precio_unitario": 34900.00},
            {"id_material": self.arena.id_material, "cantidad_sugerida": 2.5, "precio_unitario": 85000.00}
        ]
        presupuesto = guardar_presupuesto_calculado(
            id_proyecto=self.proyecto.id_proyecto,
            categoria="Obra Gris 100m2",
            items_materiales=items,
            estado="borrador"
        )
        self.assertIsNotNone(presupuesto.id_presupuesto)
        self.assertEqual(len(presupuesto.detalles), 2)
        esperado = (Decimal("20") * Decimal("34900.00")) + (Decimal("2.5") * Decimal("85000.00"))
        self.assertEqual(presupuesto.monto_total, esperado)

    def test_endpoint_calcular_materiales(self):
        resp = self.client.post(
            "/api/presupuestos/calcular-materiales",
            json={
                "area_m2": 80,
                "id_plantilla": self.plantilla.id_plantilla,
                "desperdicio_pct": 10
            },
            headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["area_m2"], 80.0)
        self.assertEqual(data["porcentaje_desperdicio"], 10.0)
        self.assertTrue(len(data["materiales"]) > 0)

    def test_endpoint_listar_plantillas(self):
        resp = self.client.get(
            "/api/plantillas",
            headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(isinstance(data, list))
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["nombre"], "Plantilla Albañilería Test")


    def test_calculo_parametrico_vivienda_niveles(self):
        # 1. Obra gris (excluye Acabados y Tomacorriente)
        res_gris = calcular_materiales_por_area(
            area_m2=100,
            tipo_obra="vivienda",
            nivel_acabado="obra_gris"
        )
        self.assertEqual(res_gris["tipo_obra"], "vivienda")
        self.assertEqual(res_gris["nivel_acabado"], "obra_gris")
        etapas_nombres = [e["nombre"] for e in res_gris["etapas"]]
        self.assertNotIn("Acabados", etapas_nombres)
        nombres_mats_gris = [m["nombre"] for m in res_gris["materiales"]]
        self.assertFalse(any("tomacorriente" in n.lower() for n in nombres_mats_gris))

        # 2. Estándar (excluye Cielo Raso PVC)
        res_estandar = calcular_materiales_por_area(
            area_m2=100,
            tipo_obra="vivienda",
            nivel_acabado="estandar"
        )
        nombres_mats_estandar = [m["nombre"] for m in res_estandar["materiales"]]
        self.assertFalse(any("cielo raso" in n.lower() for n in nombres_mats_estandar))

        # 3. Completo (incluye todo)
        res_completo = calcular_materiales_por_area(
            area_m2=100,
            tipo_obra="vivienda",
            nivel_acabado="completo"
        )
        nombres_mats_completo = [m["nombre"] for m in res_completo["materiales"]]
        self.assertTrue(any("cielo raso" in n.lower() for n in nombres_mats_completo))
        self.assertTrue(any("tomacorriente" in n.lower() for n in nombres_mats_completo))
        self.assertTrue(res_completo["total_estimado"] > 0)

    def test_calculo_parametrico_otras_obras(self):
        for tipo in ["bodega_industrial", "edificio", "remodelacion", "por_etapa"]:
            res = calcular_materiales_por_area(area_m2=50, tipo_obra=tipo)
            self.assertEqual(res["tipo_obra"], tipo)
            self.assertTrue(len(res["materiales"]) > 0)
            self.assertTrue(len(res["etapas"]) > 0)

    def test_endpoint_calcular_materiales_parametrico(self):
        resp = self.client.post(
            "/api/presupuestos/calcular-materiales",
            json={
                "area_m2": 120,
                "tipo_obra": "edificio",
                "nivel_acabado": "completo",
                "desperdicio_pct": 5
            },
            headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["tipo_obra"], "edificio")
        self.assertEqual(data["area_m2"], 120.0)
        self.assertIn("subtotales_etapa", data)
        self.assertIn("etapas", data)
        self.assertTrue(len(data["materiales"]) > 0)


if __name__ == "__main__":
    unittest.main()
