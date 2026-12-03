import os
import unittest
from unittest.mock import patch

from app import create_app
from app.config.database import db
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto
from database.migracion_id_cliente import ejecutar_migracion


class TestConfiguracionSeguridadYMigracionV2(unittest.TestCase):

    def test_cors_comodin_con_credenciales_falla_en_produccion(self):
        """12. Validación de CORS: Comodín '*' con credenciales en producción debe lanzar RuntimeError."""
        with patch.dict(os.environ, {
            "FLASK_ENV": "production",
            "CORS_ORIGINS": "*",
            "SECRET_KEY": "a" * 32
        }):
            with self.assertRaises(RuntimeError) as ctx:
                create_app()
            self.assertIn("no se permite el comodín '*'", str(ctx.exception))

    def test_secret_key_corta_en_produccion_falla(self):
        """13. Validación de SECRET_KEY: En producción debe requerir al menos 32 caracteres seguros."""
        with patch.dict(os.environ, {
            "FLASK_ENV": "production",
            "CORS_ORIGINS": "http://localhost:5173",
            "SECRET_KEY": "clave_corta_de_20_car"
        }):
            with self.assertRaises(RuntimeError) as ctx:
                create_app()
            self.assertIn("al menos 32 caracteres", str(ctx.exception))

    def test_secret_key_debil_o_por_defecto_en_produccion_falla(self):
        """Validación de SECRET_KEY: Claves por defecto conocidas son rechazadas en producción."""
        with patch.dict(os.environ, {
            "FLASK_ENV": "production",
            "CORS_ORIGINS": "http://localhost:5173",
            "SECRET_KEY": "constructora_hr_secret_key_2026_dev_mode"
        }):
            with self.assertRaises(RuntimeError) as ctx:
                create_app()
            self.assertIn("clave débil", str(ctx.exception).lower())

    def test_migracion_idempotente_ejecutar_dos_veces(self):
        """14. Migración idempotente: Se ejecuta dos veces consecutivas sin errores ni duplicaciones."""
        app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "a" * 32
        })
        with app.app_context():
            db.create_all()

            # Insertar usuario para llave foránea id_usuario
            from app.models.rol import Rol
            from app.models.usuario import Usuario
            rol = Rol(nombre="Operador", descripcion="Op", estado=True)
            db.session.add(rol)
            db.session.commit()
            usr = Usuario(nombre="Test", apellido="User", correo="testmig@empresa.com", contrasena="hash", id_rol=rol.id_rol, estado=True)
            db.session.add(usr)
            db.session.commit()

            # Insertar un cliente y un proyecto textual
            cli = Cliente(nombre="Ingeniería Caribe", tipo_documento="NIT", numero_documento="800111222", telefono="3109998877", estado="activo")
            db.session.add(cli)
            db.session.commit()

            proy = Proyecto(nombre="Puente Elevado", cliente="Ingeniería Caribe", estado="activo", id_usuario=usr.id_usuario)
            db.session.add(proy)
            db.session.commit()

            # Primera ejecución de la migración
            res1 = ejecutar_migracion(app=app)
            self.assertEqual(res1["asociados"], 1)

            # Verificar que el proyecto fue asociado
            proy_asoc = db.session.get(Proyecto, proy.id_proyecto)
            self.assertEqual(proy_asoc.id_cliente, cli.id_cliente)

            # Segunda ejecución: Debe ser completamente idempotente
            res2 = ejecutar_migracion(app=app)
            self.assertEqual(res2["ya_asociados"], 1)
            self.assertEqual(res2["asociados"], 0)
            self.assertEqual(len(res2["pendientes"]), 0)

    def test_migracion_detecta_duplicados_sin_borrar_informacion(self):
        """15. La migración detecta documentos duplicados en cliente sin eliminar ningún registro."""
        from sqlalchemy import text
        app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "a" * 32
        })
        with app.app_context():
            # Crear esquema completo sin UNIQUE en numero_documento para simular BD legada con duplicados
            with db.engine.connect() as conn:
                conn.execute(text("""
                    CREATE TABLE cliente (
                        id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
                        id_usuario INT NULL,
                        nombre VARCHAR(150) NOT NULL,
                        tipo_cliente VARCHAR(50) DEFAULT 'persona',
                        tipo_documento VARCHAR(20) DEFAULT 'CC',
                        numero_documento VARCHAR(50) NOT NULL,
                        telefono VARCHAR(50) NULL,
                        correo VARCHAR(150) NULL,
                        direccion VARCHAR(255) NULL,
                        ciudad VARCHAR(100) NULL,
                        estado VARCHAR(50) DEFAULT 'activo',
                        notas VARCHAR(500) NULL,
                        fecha_creacion DATETIME NOT NULL
                    )
                """))
                conn.execute(text("""
                    CREATE TABLE proyecto (
                        id_proyecto INTEGER PRIMARY KEY AUTOINCREMENT,
                        id_usuario INT NOT NULL,
                        id_cliente INT NULL,
                        nombre VARCHAR(150) NOT NULL,
                        descripcion VARCHAR(500) NULL,
                        cliente VARCHAR(150) NULL,
                        ubicacion VARCHAR(255) NULL,
                        area_m2 DECIMAL(10, 2) DEFAULT 0.0,
                        estado VARCHAR(50) DEFAULT 'activo',
                        fecha_creacion DATETIME NOT NULL
                    )
                """))
                conn.execute(text("""
                    INSERT INTO cliente (id_cliente, nombre, numero_documento, fecha_creacion)
                    VALUES (1, 'Empresa A', '900999888', '2026-01-01 10:00:00')
                """))
                conn.execute(text("""
                    INSERT INTO cliente (id_cliente, nombre, numero_documento, fecha_creacion)
                    VALUES (2, 'Empresa B', '900999888', '2026-01-01 10:00:00')
                """))
                conn.commit()

            # Ejecutar la migración
            res = ejecutar_migracion(app=app)
            self.assertIsNotNone(res)

            # Verificar que AMBOS clientes se conservan íntegros (no se eliminó ninguno)
            with db.engine.connect() as conn:
                total_clientes = conn.execute(text("SELECT COUNT(*) FROM cliente WHERE numero_documento = '900999888'")).scalar()
            self.assertEqual(total_clientes, 2)


if __name__ == "__main__":
    unittest.main()
