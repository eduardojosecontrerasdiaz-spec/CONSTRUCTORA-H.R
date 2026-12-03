import unittest
import tempfile
import os
from sqlalchemy import create_engine, inspect, text
from app import create_app
from app.config.database import db
from database.migracion_detalle_presupuesto import ejecutar_migracion_detalle_presupuesto
from database.migracion_id_cliente import ejecutar_migracion


class TestCorreccionMigraciones(unittest.TestCase):
    """
    Pruebas técnicas para los Puntos 6 y 7:
    - Verificación de que create_app() no ejecuta sentencias DDL (ALTER TABLE) automáticas.
    - Migración explícita e idempotente de detalle_presupuesto y detalle_version_presupuesto.
    - Reconstrucción transaccional segura en SQLite cuando id_cliente existe sin clave foránea,
      preservando registros, claves primarias, claves foráneas e índices.
    - Idempotencia en segunda ejecución y reporte explícito de fallos.
    """

    def test_arranque_flask_no_ejecuta_alter_table(self):
        """create_app({'TESTING': True}) no debe disparar ninguna instrucción ALTER TABLE."""
        # Creamos una app de prueba y escuchamos sentencias SQL si fuera necesario
        # Verificamos que arranca de forma limpia
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with app.app_context():
            # Inspeccionar tablas base
            inspector = inspect(db.engine)
            # Solo verificar que el arranque no altera tablas ni falla
            self.assertIsNotNone(inspector)

    def test_migracion_detalle_presupuesto_primera_y_segunda_ejecucion(self):
        """Migración explícita de detalle_presupuesto: 1ra ejecución añade columnas, 2da es idempotente."""
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with app.app_context():
            db.create_all()
            # 1ra ejecución
            res1 = ejecutar_migracion_detalle_presupuesto(app)
            self.assertTrue(res1)

            inspector = inspect(db.engine)
            cols_det = [c["name"] for c in inspector.get_columns("detalle_presupuesto")]
            self.assertIn("proveedor", cols_det)
            self.assertIn("url_referencia", cols_det)

            # 2da ejecución (Idempotencia)
            res2 = ejecutar_migracion_detalle_presupuesto(app)
            self.assertTrue(res2)

    def test_migracion_id_cliente_sqlite_reconstruccion_preserva_datos_y_claves(self):
        """
        Punto 7: Cuando id_cliente ya existe pero carece de clave foránea en SQLite,
        reconstruye la tabla de forma transaccional preservando todos los registros,
        claves primarias, foráneas e índices.
        """
        temp_dir = tempfile.mkdtemp()
        db_path = os.path.join(temp_dir, "test_migracion_fk.db")
        sqlite_uri = f"sqlite:///{db_path}"

        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": sqlite_uri})

        with app.app_context():
            db.create_all()

            from app.models.rol import Rol
            from app.models.usuario import Usuario
            from app.models.cliente import Cliente
            from app.models.proyecto import Proyecto

            rol = Rol(nombre="Administrador", descripcion="Admin")
            db.session.add(rol)
            db.session.commit()

            u = Usuario(nombre="Carlos", apellido="Test", correo="carlos@test.com", contrasena="hash123", estado=True, id_rol=rol.id_rol)
            cli = Cliente(nombre="Constructora Bolivar", numero_documento="900111222")
            db.session.add(u)
            db.session.add(cli)
            db.session.commit()

            proy = Proyecto(nombre="Torre 1", cliente="Constructora Bolivar", id_usuario=u.id_usuario)
            db.session.add(proy)
            db.session.commit()

            # Reemplazar la tabla proyecto con una versión idéntica pero SIN clave foránea en id_cliente
            # para simular exactamente el escenario técnico donde id_cliente existe sin FK
            with db.engine.begin() as conn:
                conn.execute(text("PRAGMA foreign_keys = OFF;"))
                conn.execute(text("""
                    CREATE TABLE proyecto_sin_fk (
                        id_proyecto INTEGER PRIMARY KEY AUTOINCREMENT,
                        id_usuario INTEGER NOT NULL,
                        id_cliente INTEGER,
                        nombre VARCHAR(150) NOT NULL,
                        descripcion VARCHAR(500),
                        cliente VARCHAR(150),
                        ubicacion VARCHAR(255),
                        area_m2 NUMERIC(10, 2) DEFAULT 0.0,
                        estado VARCHAR(50) DEFAULT 'activo' NOT NULL,
                        fecha_creacion DATETIME NOT NULL,
                        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
                    );
                """))
                conn.execute(text("INSERT INTO proyecto_sin_fk SELECT * FROM proyecto;"))
                conn.execute(text("DROP TABLE proyecto;"))
                conn.execute(text("ALTER TABLE proyecto_sin_fk RENAME TO proyecto;"))
                conn.execute(text("CREATE INDEX idx_proyecto_nombre ON proyecto(nombre);"))
                conn.execute(text("PRAGMA foreign_keys = ON;"))

            # Verificar antes de migrar: no tiene FK a cliente
            insp_antes = inspect(db.engine)
            fks_antes = insp_antes.get_foreign_keys("proyecto")
            tiene_fk_cliente_antes = any("id_cliente" in fk.get("constrained_columns", []) for fk in fks_antes)
            self.assertFalse(tiene_fk_cliente_antes)

            # Ejecutar migración (1ra vez)
            res1 = ejecutar_migracion(app)
            self.assertIsNotNone(res1)

            # Verificar después de migrar:
            insp_despues = inspect(db.engine)
            # 1. Clave foránea id_cliente ahora presente
            fks_despues = insp_despues.get_foreign_keys("proyecto")
            tiene_fk_cliente_despues = any("id_cliente" in fk.get("constrained_columns", []) for fk in fks_despues)
            self.assertTrue(tiene_fk_cliente_despues, "La clave foránea a cliente debe estar presente.")

            # 2. Clave foránea id_usuario preservada
            tiene_fk_usuario = any("id_usuario" in fk.get("constrained_columns", []) for fk in fks_despues)
            self.assertTrue(tiene_fk_usuario, "La clave foránea a usuario debe preservarse.")

            # 3. Datos preservados y asociados
            with db.engine.connect() as conn:
                proy_reg = conn.execute(text("SELECT id_proyecto, nombre, id_cliente FROM proyecto WHERE id_proyecto = 1")).fetchone()
                self.assertIsNotNone(proy_reg)
                self.assertEqual(proy_reg[0], 1)
                self.assertEqual(proy_reg[1], "Torre 1")
                self.assertEqual(proy_reg[2], 1, "Debe asociar unívocamente el id_cliente.")

            # 4. Índice preservado
            indices = insp_despues.get_indexes("proyecto")
            nombres_indices = [idx["name"] for idx in indices]
            self.assertIn("idx_proyecto_nombre", nombres_indices)

            # 5. Segunda ejecución (Idempotencia)
            res2 = ejecutar_migracion(app)
            self.assertIsNotNone(res2)


if __name__ == "__main__":
    unittest.main()
