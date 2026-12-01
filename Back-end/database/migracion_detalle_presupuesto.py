"""
Script de migración explícito e idempotente:
Incorporación de columnas opcionales 'proveedor' y 'url_referencia' en las tablas
'detalle_presupuesto' y 'detalle_version_presupuesto'.

Reemplaza el DDL automático que previamente se ejecutaba en el arranque de la aplicación Flask.
Reporta fallos explícitamente y detiene la ejecución si ocurre un error, prohibiendo el silenciamiento de excepciones.
"""

import os
import sys
import logging
from sqlalchemy import inspect, text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config.database import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("migracion_detalle_presupuesto")


def ejecutar_migracion_detalle_presupuesto(app=None):
    """
    Ejecuta la migración estructural sobre detalle_presupuesto y detalle_version_presupuesto.
    Detiene la ejecución y reporta el error ante cualquier fallo, garantizando idempotencia.
    """
    if app is None:
        app = create_app()

    with app.app_context():
        logger.info("Iniciando migración de columnas en detalle_presupuesto y detalle_version_presupuesto...")

        inspector = inspect(db.engine)
        tables = inspector.get_table_names()

        tablas_a_migrar = [
            ("detalle_presupuesto", "Catálogo Base"),
            ("detalle_version_presupuesto", "Catálogo Base")
        ]

        for tabla, valor_default in tablas_a_migrar:
            if tabla not in tables:
                logger.info(f"La tabla '{tabla}' no existe en la base de datos actual. Omitiendo.")
                continue

            columnas_existentes = {c["name"] for c in inspector.get_columns(tabla)}
            logger.info(f"Tabla '{tabla}' encontrada con {len(columnas_existentes)} columnas.")

            with db.engine.connect() as conn:
                trans = conn.begin()
                try:
                    if "proveedor" not in columnas_existentes:
                        logger.info(f"Agregando columna 'proveedor' a tabla '{tabla}'...")
                        conn.execute(text(
                            f"ALTER TABLE {tabla} ADD COLUMN proveedor VARCHAR(100) DEFAULT '{valor_default}'"
                        ))
                        logger.info(f"Columna 'proveedor' agregada exitosamente a '{tabla}'.")
                    else:
                        logger.info(f"Columna 'proveedor' ya existe en tabla '{tabla}'.")

                    if "url_referencia" not in columnas_existentes:
                        logger.info(f"Agregando columna 'url_referencia' a tabla '{tabla}'...")
                        conn.execute(text(
                            f"ALTER TABLE {tabla} ADD COLUMN url_referencia VARCHAR(500)"
                        ))
                        logger.info(f"Columna 'url_referencia' agregada exitosamente a '{tabla}'.")
                    else:
                        logger.info(f"Columna 'url_referencia' ya existe en tabla '{tabla}'.")

                    trans.commit()
                except Exception as exc:
                    trans.rollback()
                    logger.critical(
                        f"ERROR CRÍTICO: Falló la migración de la tabla '{tabla}': {exc}"
                    )
                    raise RuntimeError(
                        f"Error durante la migración de tabla '{tabla}': {exc}"
                    ) from exc

        logger.info("Migración de detalle_presupuesto y detalle_version_presupuesto finalizada exitosamente.")
        return True


if __name__ == "__main__":
    try:
        ejecutar_migracion_detalle_presupuesto()
        logger.info("Migración ejecutada satisfactoriamente.")
        sys.exit(0)
    except Exception as e:
        logger.critical(f"La migración falló: {e}")
        sys.exit(1)
