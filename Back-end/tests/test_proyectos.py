import unittest
from decimal import Decimal
from flask import Flask
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto
from app.models.presupuesto import Presupuesto
from app.services.proyecto_service import (
    crear_proyecto,
    obtener_proyecto_por_id,
    listar_proyectos,
    actualizar_proyecto,
    desactivar_proyecto,
    eliminar_proyecto
)


class TestProyectoService(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        self.rol = Rol(nombre="Ingeniero", descripcion="Ing", estado=True)
        db.session.add(self.rol)
        db.session.flush()

        self.usuario = Usuario(
            id_rol=self.rol.id_rol,
            nombre="Juan",
            apellido="Pérez",
            correo="juan@test.com",
            contrasena="hash",
            estado=True
        )
        db.session.add(self.usuario)
        db.session.flush()

        self.cliente = Cliente(
            id_usuario=self.usuario.id_usuario,
            nombre="Inversiones SAC",
            numero_documento="20556677881",
            tipo_documento="NIT",
            estado="activo"
        )
        db.session.add(self.cliente)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_crear_proyecto_con_cliente_valido(self):
        data = {
            "nombre": "Edificio Miraflores",
            "id_cliente": self.cliente.id_cliente,
            "ubicacion": "Miraflores, Lima",
            "area_m2": 150.5,
            "id_usuario": self.usuario.id_usuario,
            "estado": "activo"
        }
        proy = crear_proyecto(data)
        self.assertIsNotNone(proy.id_proyecto)
        self.assertEqual(proy.nombre, "Edificio Miraflores")
        self.assertEqual(proy.id_cliente, self.cliente.id_cliente)
        self.assertEqual(proy.cliente_relacion.nombre, "Inversiones SAC")
        self.assertEqual(proy.estado, "activo")
        self.assertEqual(Decimal(str(proy.area_m2)), Decimal("150.50"))

    def test_crear_proyecto_cliente_inexistente(self):
        data = {
            "nombre": "Edificio Fantasma",
            "id_cliente": 999999,
            "id_usuario": self.usuario.id_usuario
        }
        with self.assertRaises(ValueError) as ctx:
            crear_proyecto(data)
        self.assertIn("no existe", str(ctx.exception).lower())

    def test_crear_proyecto_area_invalida(self):
        data = {
            "nombre": "Obra Negativa",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.usuario.id_usuario,
            "area_m2": -45.0
        }
        with self.assertRaises(ValueError) as ctx:
            crear_proyecto(data)
        self.assertIn("no puede ser negativa", str(ctx.exception).lower())

    def test_crear_proyecto_estado_invalido(self):
        data = {
            "nombre": "Obra Estado Raro",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.usuario.id_usuario,
            "estado": "estado_totalmente_desconocido"
        }
        with self.assertRaises(ValueError) as ctx:
            crear_proyecto(data)
        self.assertIn("no válido", str(ctx.exception).lower())

    def test_consulta_y_actualizacion_proyecto(self):
        data = {
            "nombre": "Proyecto Alfa",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.usuario.id_usuario
        }
        proy = crear_proyecto(data)

        consultado = obtener_proyecto_por_id(proy.id_proyecto)
        self.assertEqual(consultado.nombre, "Proyecto Alfa")

        actualizado = actualizar_proyecto(proy.id_proyecto, {
            "estado": "completado",
            "ubicacion": "Bogotá D.C."
        })
        self.assertEqual(actualizado.estado, "completado")
        self.assertEqual(actualizado.ubicacion, "Bogotá D.C.")

    def test_desactivar_proyecto(self):
        data = {
            "nombre": "Proyecto Para Pausar",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.usuario.id_usuario
        }
        proy = crear_proyecto(data)
        desactivado = desactivar_proyecto(proy.id_proyecto)
        self.assertEqual(desactivado.estado, "inactivo")

    def test_eliminar_proyecto_con_presupuesto_asociado_falla(self):
        data = {
            "nombre": "Proyecto Con Presupuesto",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.usuario.id_usuario
        }
        proy = crear_proyecto(data)

        # Crear presupuesto asociado
        presupuesto = Presupuesto(
            id_proyecto=proy.id_proyecto,
            categoria="Obra Civil",
            monto_total=Decimal("500000.00"),
            estado="borrador"
        )
        db.session.add(presupuesto)
        db.session.commit()

        # Debe rechazar eliminación física para no generar presupuestos huérfanos
        with self.assertRaises(ValueError) as ctx:
            eliminar_proyecto(proy.id_proyecto)

        self.assertIn("contiene información histórica", str(ctx.exception).lower())
        self.assertIn("desactivarlo o archivarlo", str(ctx.exception).lower())

    def test_eliminar_proyecto_sin_dependencias(self):
        data = {
            "nombre": "Proyecto Sin Historial",
            "id_cliente": self.cliente.id_cliente,
            "id_usuario": self.usuario.id_usuario
        }
        proy = crear_proyecto(data)
        resultado = eliminar_proyecto(proy.id_proyecto)
        self.assertTrue(resultado)
        self.assertEqual(len(listar_proyectos()), 0)


if __name__ == "__main__":
    unittest.main()
