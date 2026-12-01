import unittest
from decimal import Decimal
from flask import Flask
from app.config.database import db
from app.models.material import Material
from app.services.material_service import (
    crear_material,
    obtener_material_por_id,
    listar_materiales,
    actualizar_material,
    eliminar_material
)


class TestMaterialService(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_crear_material_exitoso(self):
        data = {
            "nombre": "Cemento Sol",
            "descripcion": "Bolsa 42.5kg",
            "unidad_medida": "BOLSA",
            "precio_material": 31.50
        }
        mat = crear_material(data)
        self.assertIsNotNone(mat.id_material)
        self.assertEqual(mat.nombre, "Cemento Sol")
        self.assertEqual(mat.precio_material, Decimal("31.50"))

    def test_crear_material_duplicado(self):
        data = {
            "nombre": "Cemento Sol",
            "unidad_medida": "BOLSA",
            "precio_material": 31.50
        }
        crear_material(data)
        with self.assertRaises(ValueError):
            crear_material(data)

    def test_listar_y_actualizar_material(self):
        mat = crear_material({
            "nombre": "Yeso Cerámico",
            "unidad_medida": "BOLSA",
            "precio_material": 18.00
        })
        materiales = listar_materiales()
        self.assertEqual(len(materiales), 1)

        act = actualizar_material(mat.id_material, {"precio_material": 20.00})
        self.assertEqual(act.precio_material, Decimal("20.00"))

    def test_eliminar_material_soft_delete(self):
        mat = crear_material({
            "nombre": "Tubo PVC 1/2",
            "unidad_medida": "TUBO",
            "precio_material": 12.00
        })
        eliminar_material(mat.id_material)
        # Debe marcarse como inactivo y no aparecer en listado activo
        self.assertEqual(len(listar_materiales()), 0)


if __name__ == "__main__":
    unittest.main()
