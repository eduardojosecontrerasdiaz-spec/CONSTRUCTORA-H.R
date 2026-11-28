import unittest
from flask import Flask
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto
from app.services.cliente_service import (
    crear_cliente,
    obtener_cliente_por_id,
    listar_clientes,
    actualizar_cliente,
    desactivar_cliente,
    activar_cliente,
    eliminar_cliente
)


class TestClienteService(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        self.rol = Rol(nombre="Administrador", descripcion="Admin", estado=True)
        db.session.add(self.rol)
        db.session.flush()

        self.usuario = Usuario(
            id_rol=self.rol.id_rol,
            nombre="Admin",
            apellido="General",
            correo="admin@test.com",
            contrasena="hash",
            estado=True
        )
        db.session.add(self.usuario)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_crear_cliente_valido(self):
        data = {
            "nombre": "Mariana López",
            "telefono": "+57 312 345 6789",
            "correo": "mariana@test.com",
            "ciudad": "Bogotá",
            "numero_documento": "1098765432",
            "tipo_documento": "CC",
            "id_usuario": self.usuario.id_usuario
        }
        cli = crear_cliente(data)
        self.assertIsNotNone(cli.id_cliente)
        self.assertEqual(cli.nombre, "Mariana López")
        self.assertEqual(cli.numero_documento, "1098765432")
        self.assertEqual(cli.estado, "activo")

    def test_crear_cliente_nombre_vacio(self):
        with self.assertRaises(ValueError) as ctx:
            crear_cliente({
                "nombre": "   ",
                "numero_documento": "12345678"
            })
        self.assertIn("nombre", str(ctx.exception).lower())

    def test_crear_cliente_documento_duplicado(self):
        data1 = {
            "nombre": "Cliente Uno",
            "numero_documento": "99988877",
            "tipo_documento": "CC"
        }
        crear_cliente(data1)

        data2 = {
            "nombre": "Cliente Dos",
            "numero_documento": "99988877",
            "tipo_documento": "CC"
        }
        with self.assertRaises(ValueError) as ctx:
            crear_cliente(data2)
        self.assertIn("ya existe un cliente", str(ctx.exception).lower())

    def test_crear_cliente_documento_invalido(self):
        # Rechaza 'S/D' explícitamente
        with self.assertRaises(ValueError) as ctx:
            crear_cliente({
                "nombre": "Cliente Sin Doc",
                "numero_documento": "S/D"
            })
        self.assertIn("no se permite 's/d'", str(ctx.exception).lower())

        # Rechaza documento vacío
        with self.assertRaises(ValueError):
            crear_cliente({
                "nombre": "Cliente Doc Vacio",
                "numero_documento": ""
            })

    def test_actualizar_cliente(self):
        cli = crear_cliente({
            "nombre": "Juan Pérez",
            "correo": "juan@correo.com",
            "numero_documento": "100200300"
        })
        actualizado = actualizar_cliente(cli.id_cliente, {
            "ciudad": "Medellín",
            "telefono": "+57 300 111 2233"
        })
        self.assertEqual(actualizado.ciudad, "Medellín")
        self.assertEqual(actualizado.telefono, "+57 300 111 2233")

    def test_desactivar_y_activar_cliente(self):
        cli = crear_cliente({
            "nombre": "Carlos Gómez",
            "numero_documento": "12344321"
        })
        self.assertEqual(cli.estado, "activo")

        desactivado = desactivar_cliente(cli.id_cliente)
        self.assertEqual(desactivado.estado, "inactivo")

        reactivado = activar_cliente(cli.id_cliente)
        self.assertEqual(reactivado.estado, "activo")

    def test_eliminar_cliente_con_proyectos_asociados_falla(self):
        cli = crear_cliente({
            "nombre": "Empresa Constructora SAS",
            "numero_documento": "900123456-1"
        })
        proy = Proyecto(
            id_usuario=self.usuario.id_usuario,
            id_cliente=cli.id_cliente,
            nombre="Torre Alborada",
            cliente=cli.nombre,
            estado="activo"
        )
        db.session.add(proy)
        db.session.commit()

        # Debe denegar eliminación física para proteger la integridad referencial
        with self.assertRaises(ValueError) as ctx:
            eliminar_cliente(cli.id_cliente)

        self.assertIn("proyecto(s) histórico(s) asociado(s)", str(ctx.exception).lower())
        self.assertIn("desactivación lógica", str(ctx.exception).lower())

    def test_eliminar_cliente_sin_proyectos_exitoso(self):
        cli = crear_cliente({
            "nombre": "Cliente Sin Proyectos",
            "numero_documento": "555444333"
        })
        resultado = eliminar_cliente(cli.id_cliente)
        self.assertTrue(resultado)
        self.assertEqual(len(listar_clientes()), 0)


if __name__ == "__main__":
    unittest.main()
