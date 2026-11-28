"""
Script de migración segura e idempotente: Incorporación de id_cliente en tabla proyecto
y verificación de integridad referencial e índices únicos.
Conserva datos históricos y asocia proyectos a clientes existentes de forma unívoca.
"""

import os
import sys
import logging
from sqlalchemy import inspect, text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config.database import db
from app.models.proyecto import Proyecto
from app.models.cliente import Cliente

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("migracion_id_cliente")


def ejecutar_migracion(app=None):
    """
    Ejecuta la migración estructural y de datos de forma idempotente:
    1. Asegura existencia de columna id_cliente en tabla proyecto.
    2. Comprueba independientemente y agrega la clave foránea si está ausente.
    3. Audita unicidad de cliente.numero_documento y crea índice UNIQUE si no hay duplicados.
    4. Asocia proyectos existentes con clientes de forma unívoca y segura.
    """
    if app is None:
        app = create_app()

    with app.app_context():
        logger.info("Iniciando auditoría y migración de la relación Cliente -> Proyecto...")

        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        dialect = db.engine.dialect.name

        if "proyecto" not in tables or "cliente" not in tables:
            logger.warning("Las tablas 'proyecto' o 'cliente' aún no existen. Creando esquema base...")
            db.create_all()
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()

        # 1. Comprobación y creación de columna id_cliente en proyecto
        cols = [c["name"] for c in inspector.get_columns("proyecto")]
        with db.engine.connect() as conn:
            if "id_cliente" not in cols:
                logger.info("Agregando columna 'id_cliente' a la tabla 'proyecto'...")
                if dialect == "sqlite":
                    conn.execute(text("ALTER TABLE proyecto ADD COLUMN id_cliente INTEGER REFERENCES cliente(id_cliente)"))
                else:
                    conn.execute(text("ALTER TABLE proyecto ADD COLUMN id_cliente INT NULL"))
                conn.commit()
                logger.info("Columna 'id_cliente' incorporada exitosamente.")
            else:
                logger.info("La columna 'id_cliente' ya existe en la tabla 'proyecto'.")

        # Refrescar inspector
        inspector = inspect(db.engine)

        # 2. Comprobación independiente de clave foránea fk_proyecto_cliente
        fks = inspector.get_foreign_keys("proyecto")
        tiene_fk_cliente = any("id_cliente" in fk.get("constrained_columns", []) for fk in fks)

        if not tiene_fk_cliente:
            logger.info("Clave foránea para 'id_cliente' ausente. Creando restricción referencial...")
            if dialect == "sqlite":
                # En SQLite, si id_cliente ya existía sin clave foránea, se requiere reconstrucción
                # de tabla transaccional y segura preservando todos los registros e integridad.
                logger.info("Ejecutando reconstrucción transaccional de tabla 'proyecto' en SQLite...")
                try:
                    with db.engine.begin() as conn:
                        conn.execute(text("PRAGMA foreign_keys = OFF;"))
                        conn.execute(text("""
                            CREATE TABLE proyecto_reconstruido (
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
                                FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario),
                                FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente)
                            );
                        """))

                        cols_actuales = [c["name"] for c in inspector.get_columns("proyecto")]
                        cols_comunes = [
                            c for c in [
                                "id_proyecto", "id_usuario", "id_cliente", "nombre", "descripcion",
                                "cliente", "ubicacion", "area_m2", "estado", "fecha_creacion"
                            ] if c in cols_actuales
                        ]
                        cols_str = ", ".join(cols_comunes)

                        conn.execute(text(f"""
                            INSERT INTO proyecto_reconstruido ({cols_str})
                            SELECT {cols_str} FROM proyecto;
                        """))

                        conn.execute(text("DROP TABLE proyecto;"))
                        conn.execute(text("ALTER TABLE proyecto_reconstruido RENAME TO proyecto;"))

                        # Recrear índices existentes
                        for idx in inspector.get_indexes("proyecto"):
                            idx_name = idx.get("name")
                            idx_cols = idx.get("column_names", [])
                            unique_kw = "UNIQUE" if idx.get("unique") else ""
                            if idx_name and idx_cols and not idx_name.startswith("sqlite_"):
                                cols_idx_str = ", ".join(idx_cols)
                                conn.execute(text(f"CREATE {unique_kw} INDEX IF NOT EXISTS {idx_name} ON proyecto ({cols_idx_str});"))

                        conn.execute(text("PRAGMA foreign_keys = ON;"))
                    logger.info("Tabla 'proyecto' reconstruida exitosamente con clave foránea en SQLite.")
                except Exception as exc:
                    logger.critical(f"Error crítico durante reconstrucción de tabla en SQLite: {exc}")
                    raise RuntimeError(f"Fallo en reconstrucción de tabla 'proyecto': {exc}") from exc
            else:
                # En MySQL: inspeccionar constraints reales en information_schema
                db_name = db.engine.url.database or "constructora_hr_db"
                with db.engine.connect() as conn:
                    kcu_query = text("""
                        SELECT CONSTRAINT_NAME
                        FROM information_schema.KEY_COLUMN_USAGE
                        WHERE TABLE_SCHEMA = :schema
                          AND TABLE_NAME = 'proyecto'
                          AND COLUMN_NAME = 'id_cliente'
                          AND REFERENCED_TABLE_NAME = 'cliente'
                          AND REFERENCED_COLUMN_NAME = 'id_cliente';
                    """)
                    fk_existente = conn.execute(kcu_query, {"schema": db_name}).fetchone()

                if not fk_existente:
                    logger.info("Agregando clave foránea 'fk_proyecto_cliente' en MySQL...")
                    with db.engine.begin() as conn:
                        try:
                            conn.execute(text(
                                "ALTER TABLE proyecto ADD CONSTRAINT fk_proyecto_cliente "
                                "FOREIGN KEY (id_cliente) REFERENCES cliente(id_cliente)"
                            ))
                            logger.info("Restricción 'fk_proyecto_cliente' creada exitosamente en MySQL.")
                        except Exception as fk_err:
                            logger.critical(f"ERROR CRÍTICO: No se pudo crear clave foránea en MySQL: {fk_err}")
                            raise RuntimeError(f"Fallo al crear clave foránea en MySQL: {fk_err}") from fk_err
                else:
                    logger.info(f"Clave foránea en 'id_cliente' ya activa en MySQL: {fk_existente[0]}")
        else:
            logger.info("La clave foránea 'fk_proyecto_cliente' ya se encuentra activa.")

        # 3. Comprobación de duplicados en cliente.numero_documento y creación de índice UNIQUE
        with db.engine.connect() as conn:
            # Buscar si existen documentos duplicados
            if dialect == "sqlite":
                check_dups_sql = text(
                    "SELECT numero_documento, COUNT(*) as c FROM cliente "
                    "WHERE numero_documento IS NOT NULL AND TRIM(numero_documento) != '' "
                    "GROUP BY numero_documento HAVING COUNT(*) > 1"
                )
            else:
                check_dups_sql = text(
                    "SELECT numero_documento, COUNT(*) as c FROM cliente "
                    "WHERE numero_documento IS NOT NULL AND TRIM(numero_documento) != '' "
                    "GROUP BY numero_documento HAVING c > 1"
                )

            duplicados = conn.execute(check_dups_sql).fetchall()

            if duplicados:
                logger.warning(
                    f"ATENCIÓN: Se encontraron {len(duplicados)} números de documento duplicados en 'cliente'. "
                    "No se aplicará el índice UNIQUE para no eliminar ni alterar datos existentes. "
                    "Se requiere resolución manual de los siguientes documentos:"
                )
                for d in duplicados:
                    logger.warning(f"  - Documento duplicado: '{d[0]}' ({d[1]} registros)")
            else:
                logger.info("Verificación de duplicados en 'numero_documento': No se hallaron duplicados.")
                # Verificar si ya existe un índice o restricción UNIQUE
                indices = inspector.get_indexes("cliente")
                unique_cons = inspector.get_unique_constraints("cliente")

                tiene_unique_doc = any(
                    idx.get("unique") and "numero_documento" in idx.get("column_names", [])
                    for idx in indices
                ) or any(
                    "numero_documento" in uc.get("column_names", [])
                    for uc in unique_cons
                )

                if not tiene_unique_doc:
                    logger.info("Creando índice UNIQUE en cliente(numero_documento)...")
                    try:
                        conn.execute(text(
                            "CREATE UNIQUE INDEX uq_cliente_numero_documento ON cliente(numero_documento)"
                        ))
                        conn.commit()
                        logger.info("Índice 'uq_cliente_numero_documento' creado exitosamente.")
                    except Exception as idx_err:
                        logger.warning(f"Aviso al crear índice único de documento: {idx_err}")
                else:
                    logger.info("El índice o restricción UNIQUE en 'cliente.numero_documento' ya existe.")

        # 4. Migración y asociación unívoca de proyectos existentes
        proyectos = Proyecto.query.all()
        logger.info(f"Total de proyectos encontrados para evaluación: {len(proyectos)}")

        asociados = 0
        ya_asociados = 0
        pendientes_revision = []

        todos_clientes = Cliente.query.all()
        clientes_por_nombre = {}
        for c in todos_clientes:
            key = c.nombre.strip().lower()
            clientes_por_nombre.setdefault(key, []).append(c)

        for proy in proyectos:
            if proy.id_cliente is not None:
                ya_asociados += 1
                continue

            nombre_cliente = (proy.cliente or "").strip().lower()
            if not nombre_cliente:
                pendientes_revision.append({
                    "id_proyecto": proy.id_proyecto,
                    "nombre_proyecto": proy.nombre,
                    "motivo": "Campo cliente vacío o nulo"
                })
                continue

            coincidencias = clientes_por_nombre.get(nombre_cliente, [])

            if len(coincidencias) == 1:
                cli_match = coincidencias[0]
                proy.id_cliente = cli_match.id_cliente
                asociados += 1
                logger.info(f"Proyecto ID {proy.id_proyecto} ('{proy.nombre}') asociado unívocamente al cliente ID {cli_match.id_cliente} ('{cli_match.nombre}').")
            elif len(coincidencias) > 1:
                pendientes_revision.append({
                    "id_proyecto": proy.id_proyecto,
                    "nombre_proyecto": proy.nombre,
                    "cliente_texto": proy.cliente,
                    "motivo": f"Múltiples clientes ({len(coincidencias)}) comparten el nombre. Requiere resolución manual."
                })
            else:
                pendientes_revision.append({
                    "id_proyecto": proy.id_proyecto,
                    "nombre_proyecto": proy.nombre,
                    "cliente_texto": proy.cliente,
                    "motivo": "El cliente textual no tiene un registro correspondiente en la tabla 'cliente'."
                })

        db.session.commit()

        logger.info("=== RESUMEN DE MIGRACIÓN ===")
        logger.info(f"Proyectos ya asociados previamente: {ya_asociados}")
        logger.info(f"Proyectos asociados automáticamente: {asociados}")
        logger.info(f"Proyectos que requieren revisión manual: {len(pendientes_revision)}")

        return {
            "total": len(proyectos),
            "ya_asociados": ya_asociados,
            "asociados": asociados,
            "pendientes": pendientes_revision
        }


if __name__ == "__main__":
    ejecutar_migracion()
