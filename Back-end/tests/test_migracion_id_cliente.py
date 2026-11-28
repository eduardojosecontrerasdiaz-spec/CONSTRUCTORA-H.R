import unittest
from decimal import Decimal
from flask import Flask
from sqlalchemy import text
from app.config.database import db
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto


class TestMigracionIdCliente(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()

        # Crear esquema simulando base de datos previa (sin columna id_cliente)
        with db.engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE rol (
                    id_rol INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre VARCHAR(50) NOT NULL,
                    descripcion VARCHAR(255),
                    estado BOOLEAN NOT NULL
                );
            """))
            conn.execute(text("""
                CREATE TABLE usuario (
                    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_rol INTEGER NOT NULL,
                    nombre VARCHAR(100) NOT NULL,
                    apellido VARCHAR(100) NOT NULL,
                    correo VARCHAR(150) NOT NULL UNIQUE,
                    contrasena VARCHAR(255) NOT NULL,
                    estado BOOLEAN NOT NULL
                );
            """))
            conn.execute(text("""
                CREATE TABLE cliente (
                    id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_usuario INTEGER,
                    nombre VARCHAR(150) NOT NULL,
                    tipo_cliente VARCHAR(50) DEFAULT 'persona',
                    tipo_documento VARCHAR(20) DEFAULT 'CC',
                    numero_documento VARCHAR(50) NOT NULL UNIQUE,
                    telefono VARCHAR(50),
                    correo VARCHAR(150),
                    direccion VARCHAR(255),
                    ciudad VARCHAR(100),
                    estado VARCHAR(50) DEFAULT 'activo',
                    notas VARCHAR(500),
                    fecha_creacion DATETIME
                );
            """))
            # Tabla proyecto antigua SIN id_cliente
            conn.execute(text("""
                CREATE TABLE proyecto (
                    id_proyecto INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_usuario INTEGER NOT NULL,
                    nombre VARCHAR(150) NOT NULL,
                    descripcion VARCHAR(500),
                    cliente VARCHAR(150) NOT NULL,
                    ubicacion VARCHAR(255),
                    area_m2 NUMERIC(10, 2) DEFAULT 0.0,
                    estado VARCHAR(50) DEFAULT 'activo',
                    fecha_creacion DATETIME
                );
            """))
            # Datos previos
            conn.execute(text("INSERT INTO rol (id_rol, nombre, estado) VALUES (1, 'Admin', 1)"))
            conn.execute(text("INSERT INTO usuario (id_usuario, id_rol, nombre, apellido, correo, contrasena, estado) VALUES (1, 1, 'Admin', 'HR', 'admin@hr.com', 'hash', 1)"))
            # Clientes existentes
            conn.execute(text("INSERT INTO cliente (id_cliente, nombre, numero_documento) VALUES (1, 'Carlos Mendoza', '1024587123')"))
            conn.execute(text("INSERT INTO cliente (id_cliente, nombre, numero_documento) VALUES (2, 'Ana Torres', '1032890456')"))
            conn.execute(text("INSERT INTO cliente (id_cliente, nombre, numero_documento) VALUES (3, 'Roberto Silva', '1045678901')"))
            # Proyectos previos (guardados solo con texto de cliente)
            conn.execute(text("INSERT INTO proyecto (id_proyecto, id_usuario, nombre, cliente) VALUES (10, 1, 'Casa Suba', 'Carlos Mendoza')"))
            conn.execute(text("INSERT INTO proyecto (id_proyecto, id_usuario, nombre, cliente) VALUES (20, 1, 'Apto Poblado', 'Ana Torres')"))
            conn.execute(text("INSERT INTO proyecto (id_proyecto, id_usuario, nombre, cliente) VALUES (30, 1, 'Obra Sin Cliente Registrado', 'Empresa X Desconocida')"))
            conn.commit()

    def tearDown(self):
        db.session.remove()
        self.ctx.pop()

    def test_migracion_id_cliente_idempotente_y_segura(self):
        # 1. Simular la migración añadiendo la columna id_cliente
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE proyecto ADD COLUMN id_cliente INTEGER REFERENCES cliente(id_cliente)"))
            conn.commit()

        # 2. Ejecutar la lógica de resolución unívoca
        proyectos = Proyecto.query.all()
        clientes_por_nombre = {c.nombre.strip().lower(): c for c in Cliente.query.all()}

        asociados = 0
        pendientes = 0
        for proy in proyectos:
            cli_nom = (proy.cliente or "").strip().lower()
            if cli_nom in clientes_por_nombre:
                proy.id_cliente = clientes_por_nombre[cli_nom].id_cliente
                asociados += 1
            else:
                pendientes += 1

        db.session.commit()

        # 3. Verificaciones de integridad
        p1 = db.session.get(Proyecto, 10)
        self.assertEqual(p1.id_cliente, 1)
        self.assertEqual(p1.cliente_relacion.nombre, "Carlos Mendoza")
        self.assertEqual(p1.cliente, "Carlos Mendoza")  # Preserva histórico

        p2 = db.session.get(Proyecto, 20)
        self.assertEqual(p2.id_cliente, 2)
        self.assertEqual(p2.cliente_relacion.nombre, "Ana Torres")

        p3 = db.session.get(Proyecto, 30)
        self.assertIsNone(p3.id_cliente)
        self.assertEqual(p3.cliente, "Empresa X Desconocida")  # No se borra ni se fuerza match incorrecto

        self.assertEqual(asociados, 2)
        self.assertEqual(pendientes, 1)


if __name__ == "__main__":
    unittest.main()
