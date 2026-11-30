from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.config.database import db
from app.models.presupuesto import Presupuesto
from app.models.detalle_presupuesto import DetallePresupuesto
from app.models.material import Material
from app.models.proyecto import Proyecto
from app.models.version_presupuesto import VersionPresupuesto
from app.models.detalle_version_presupuesto import DetalleVersionPresupuesto


DOS_DECIMALES = Decimal("0.01")
CERO = Decimal("0.00")

# Límites de los campos NUMERIC acordados para el servicio.
MAX_CANTIDAD = Decimal("99999999.99")
MAX_IMPORTE = Decimal("9999999999.99")


def _convertir_decimal(valor, nombre):
    """Convierte un valor a Decimal y rechaza valores no válidos."""
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} debe ser un número válido.")

    if not numero.is_finite():
        raise ValueError(f"{nombre} debe ser un número finito.")

    return numero


def _validar_identificador(valor, nombre):
    """Valida que el identificador sea un entero positivo."""
    if isinstance(valor, bool):
        raise ValueError(f"{nombre} debe ser un entero positivo.")

    try:
        identificador = int(valor)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"{nombre} debe ser un entero positivo.")

    if identificador <= 0 or str(valor).strip() != str(identificador):
        raise ValueError(f"{nombre} debe ser un entero positivo.")

    return identificador


def _validar_limite_numeric(valor, maximo, nombre):
    """Comprueba que un valor no supere el límite permitido."""
    if valor > maximo:
        raise ValueError(
            f"{nombre} excede el límite máximo permitido ({maximo})."
        )


def crear_presupuesto(data):
    """Crea un presupuesto nuevo en estado borrador."""
    if not isinstance(data, dict):
        raise ValueError("Los datos del presupuesto deben ser un diccionario.")

    id_proyecto = _validar_identificador(
        data.get("id_proyecto"), "El identificador del proyecto"
    )

    categoria = data.get("categoria")
    if not isinstance(categoria, str) or not categoria.strip():
        raise ValueError("La categoría es obligatoria.")

    categoria = categoria.strip()
    if len(categoria) > 100:
        raise ValueError("La categoría no puede superar los 100 caracteres.")

    try:
        proyecto = db.session.get(Proyecto, id_proyecto)
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error al consultar el proyecto en la base de datos."
        ) from exc

    if proyecto is None:
        raise ValueError("El proyecto indicado no existe.")

    try:
        presupuesto = Presupuesto(
            id_proyecto=id_proyecto,
            categoria=categoria,
            monto_total=CERO,
            estado="borrador",
        )

        db.session.add(presupuesto)
        db.session.commit()
        return presupuesto

    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error al guardar el presupuesto en la base de datos."
        ) from exc


def obtener_presupuesto_por_id(identificador):
    """Busca un presupuesto por su identificador."""
    id_presupuesto = _validar_identificador(
        identificador, "El identificador del presupuesto"
    )

    try:
        return db.session.get(Presupuesto, id_presupuesto)
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error al consultar el presupuesto en la base de datos."
        ) from exc


def listar_presupuestos_por_proyecto(id_proyecto):
    """Lista los presupuestos asociados a un proyecto."""
    id_proyecto = _validar_identificador(
        id_proyecto, "El identificador del proyecto"
    )

    try:
        return (
            Presupuesto.query
            .filter_by(id_proyecto=id_proyecto)
            .all()
        )
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error al listar los presupuestos del proyecto."
        ) from exc


def agregar_detalle_presupuesto(id_presupuesto, data):
    """Agrega un material al presupuesto y recalcula su monto total."""
    if not isinstance(data, dict):
        raise ValueError("Los datos del detalle deben ser un diccionario.")

    id_presupuesto = _validar_identificador(
        id_presupuesto, "El identificador del presupuesto"
    )
    id_material = _validar_identificador(
        data.get("id_material"), "El identificador del material"
    )

    cantidad = _convertir_decimal(
        data.get("cantidad"), "La cantidad"
    )

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")

    cantidad = cantidad.quantize(
        DOS_DECIMALES, rounding=ROUND_HALF_UP
    )

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")

    _validar_limite_numeric(
        cantidad, MAX_CANTIDAD, "La cantidad"
    )

    try:
        presupuesto = db.session.get(Presupuesto, id_presupuesto)
        material = db.session.get(Material, id_material)

        if presupuesto is None:
            raise ValueError("El presupuesto indicado no existe.")

        if presupuesto.estado in ("aprobado", "archivado"):
            raise ValueError(
                f"No se pueden agregar partidas a un presupuesto en estado '{presupuesto.estado}'."
            )

        if material is None:
            raise ValueError("El material indicado no existe.")

        precio_unitario = _convertir_decimal(
            material.precio_material, "El precio del material"
        )

        if precio_unitario < 0:
            raise ValueError("El precio del material no puede ser negativo.")

        precio_unitario = precio_unitario.quantize(
            DOS_DECIMALES, rounding=ROUND_HALF_UP
        )

        subtotal = (cantidad * precio_unitario).quantize(
            DOS_DECIMALES, rounding=ROUND_HALF_UP
        )

        _validar_limite_numeric(
            subtotal, MAX_IMPORTE, "El subtotal"
        )

        # Si se envía un precio_unitario explícito en data (ej. proveniente de tienda en vivo), respetarlo
        if data.get("precio_unitario") is not None:
            custom_precio = _convertir_decimal(
                data.get("precio_unitario"), "El precio unitario"
            )
            if custom_precio < 0:
                raise ValueError("El precio unitario no puede ser negativo.")
            precio_unitario = custom_precio.quantize(
                DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            subtotal = (cantidad * precio_unitario).quantize(
                DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            _validar_limite_numeric(subtotal, MAX_IMPORTE, "El subtotal")

        kwargs_detalle = {
            "id_presupuesto": id_presupuesto,
            "id_material": id_material,
            "cantidad": cantidad,
            "precio_unitario": precio_unitario,
            "subtotal": subtotal,
        }
        if "proveedor" in data and isinstance(data["proveedor"], str):
            kwargs_detalle["proveedor"] = data["proveedor"].strip()[:100]
        if "url_referencia" in data and isinstance(data["url_referencia"], str):
            kwargs_detalle["url_referencia"] = data["url_referencia"].strip()[:500]

        detalle = DetallePresupuesto(**kwargs_detalle)

        db.session.add(detalle)
        db.session.flush()

        detalles = (
            DetallePresupuesto.query
            .filter_by(id_presupuesto=id_presupuesto)
            .all()
        )

        monto_total = sum(
            (
                _convertir_decimal(
                    item.subtotal, "El subtotal del detalle"
                )
                for item in detalles
            ),
            CERO,
        ).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

        _validar_limite_numeric(
            monto_total, MAX_IMPORTE, "El monto total del presupuesto"
        )

        presupuesto.monto_total = monto_total

        db.session.commit()
        return detalle

    except ValueError:
        db.session.rollback()
        raise

    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error inesperado al persistir el detalle del presupuesto."
        ) from exc


def crear_version_presupuesto(id_presupuesto, motivo=None):
    """Crea una copia histórica del presupuesto y sus detalles actuales."""

    id_presup_val = _validar_identificador(
        id_presupuesto, "El identificador del presupuesto"
    )

    if motivo is not None:
        if not isinstance(motivo, str):
            raise ValueError("El motivo debe ser una cadena de texto.")

        motivo = motivo.strip()

        if len(motivo) > 500:
            raise ValueError("El motivo no puede superar los 500 caracteres.")

    try:
        # Bloqueo pesimista de la fila del presupuesto.
        # populate_existing fuerza la recarga desde la base de datos.
        presupuesto = (
            db.session.query(Presupuesto)
            .filter_by(id_presupuesto=id_presup_val)
            .populate_existing()
            .with_for_update()
            .first()
        )

        if presupuesto is None:
            raise ValueError("El presupuesto indicado no existe.")

        # Obtener la última versión para calcular el consecutivo.
        ultima_version = (
            VersionPresupuesto.query
            .filter_by(id_presupuesto=id_presup_val)
            .order_by(VersionPresupuesto.numero_version.desc())
            .first()
        )

        siguiente_numero = (
            ultima_version.numero_version + 1
            if ultima_version
            else 1
        )

        # Marcar las versiones activas anteriores como históricas.
        versiones_activas = (
            VersionPresupuesto.query
            .filter_by(
                id_presupuesto=id_presup_val,
                estado="activa"
            )
            .all()
        )

        for version in versiones_activas:
            version.estado = "historica"

        # Crear la nueva versión (snapshot de la cabecera).
        nueva_version = VersionPresupuesto(
            id_presupuesto=id_presup_val,
            numero_version=siguiente_numero,
            monto_total=presupuesto.monto_total,
            motivo=motivo if motivo else None,
            estado="activa",
        )

        db.session.add(nueva_version)
        db.session.flush()

        # Copiar los detalles vigentes del presupuesto.
        detalles_actuales = (
            DetallePresupuesto.query
            .filter_by(id_presupuesto=id_presup_val)
            .all()
        )

        for item in detalles_actuales:
            kwargs_ver = {
                "id_version": nueva_version.id_version,
                "id_material": item.id_material,
                "cantidad": item.cantidad,
                "precio_unitario": item.precio_unitario,
                "subtotal": item.subtotal,
            }
            prov_val = getattr(item, "proveedor", None)
            if isinstance(prov_val, str):
                kwargs_ver["proveedor"] = prov_val
            url_val = getattr(item, "url_referencia", None)
            if isinstance(url_val, str):
                kwargs_ver["url_referencia"] = url_val

            detalle_version = DetalleVersionPresupuesto(**kwargs_ver)
            db.session.add(detalle_version)

        # Guardar cabecera y detalles en una sola transacción.
        db.session.commit()

        return nueva_version

    except ValueError:
        db.session.rollback()
        raise

    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error inesperado al crear la versión del presupuesto."
        ) from exc


def listar_versiones_por_presupuesto(id_presupuesto):
    """Lista todas las versiones históricas asociadas a un presupuesto."""

    id_presup_val = _validar_identificador(
        id_presupuesto, "El identificador del presupuesto"
    )

    try:
        presupuesto = db.session.get(Presupuesto, id_presup_val)

        if presupuesto is None:
            raise ValueError("El presupuesto indicado no existe.")

        return (
            VersionPresupuesto.query
            .filter_by(id_presupuesto=id_presup_val)
            .order_by(VersionPresupuesto.numero_version.asc())
            .all()
        )

    except ValueError:
        db.session.rollback()
        raise

    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(
            "Error al listar las versiones del presupuesto."
        ) from exc


def actualizar_detalle_presupuesto(id_presupuesto, id_detalle, data):
    """Actualiza la cantidad y/o precio unitario de un detalle y recalcula el monto total."""
    id_pres = _validar_identificador(id_presupuesto, "El identificador del presupuesto")
    id_det = _validar_identificador(id_detalle, "El identificador del detalle")
    if not isinstance(data, dict):
        raise ValueError("Los datos del detalle deben ser un diccionario.")

    try:
        presupuesto = db.session.get(Presupuesto, id_pres)
        if not presupuesto:
            raise ValueError("El presupuesto indicado no existe.")
        if presupuesto.estado in ("aprobado", "archivado"):
            raise ValueError(f"No se pueden modificar detalles de un presupuesto en estado '{presupuesto.estado}'.")

        detalle = db.session.get(DetallePresupuesto, id_det)
        if not detalle or detalle.id_presupuesto != id_pres:
            raise ValueError("El detalle indicado no existe en este presupuesto.")

        if "cantidad" in data:
            cant = _convertir_decimal(data["cantidad"], "La cantidad")
            if cant <= 0:
                raise ValueError("La cantidad debe ser mayor que cero.")
            cant = cant.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
            _validar_limite_numeric(cant, MAX_CANTIDAD, "La cantidad")
            detalle.cantidad = cant

        if "precio_unitario" in data:
            prec = _convertir_decimal(data["precio_unitario"], "El precio unitario")
            if prec < 0:
                raise ValueError("El precio unitario no puede ser negativo.")
            prec = prec.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
            detalle.precio_unitario = prec

        if "proveedor" in data:
            detalle.proveedor = str(data["proveedor"])[:100] if data["proveedor"] else "Catálogo Base"
        if "url_referencia" in data:
            detalle.url_referencia = str(data["url_referencia"])[:500] if data["url_referencia"] else None

        subtotal = (detalle.cantidad * detalle.precio_unitario).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
        _validar_limite_numeric(subtotal, MAX_IMPORTE, "El subtotal")
        detalle.subtotal = subtotal

        db.session.flush()

        detalles = DetallePresupuesto.query.filter_by(id_presupuesto=id_pres).all()
        monto_total = sum(
            (_convertir_decimal(item.subtotal, "El subtotal del detalle") for item in detalles),
            CERO
        ).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
        _validar_limite_numeric(monto_total, MAX_IMPORTE, "El monto total del presupuesto")
        presupuesto.monto_total = monto_total

        db.session.commit()
        return detalle
    except ValueError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al actualizar detalle del presupuesto: {str(exc)}") from exc


def eliminar_detalle_presupuesto(id_presupuesto, id_detalle):
    """Elimina una partida/detalle y recalcula el monto total del presupuesto."""
    id_pres = _validar_identificador(id_presupuesto, "El identificador del presupuesto")
    id_det = _validar_identificador(id_detalle, "El identificador del detalle")

    try:
        presupuesto = db.session.get(Presupuesto, id_pres)
        if not presupuesto:
            raise ValueError("El presupuesto indicado no existe.")
        if presupuesto.estado in ("aprobado", "archivado"):
            raise ValueError(f"No se pueden eliminar detalles de un presupuesto en estado '{presupuesto.estado}'.")

        detalle = db.session.get(DetallePresupuesto, id_det)
        if not detalle or detalle.id_presupuesto != id_pres:
            raise ValueError("El detalle indicado no existe en este presupuesto.")

        db.session.delete(detalle)
        db.session.flush()

        detalles = DetallePresupuesto.query.filter_by(id_presupuesto=id_pres).all()
        monto_total = sum(
            (_convertir_decimal(item.subtotal, "El subtotal del detalle") for item in detalles),
            CERO
        ).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
        presupuesto.monto_total = monto_total

        db.session.commit()
        return True
    except ValueError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al eliminar detalle del presupuesto: {str(exc)}") from exc


def actualizar_estado_presupuesto(id_presupuesto, nuevo_estado, motivo_rechazo=None):
    """Actualiza el estado de un presupuesto controlando transiciones permitidas y motivos de rechazo."""
    id_pres = _validar_identificador(id_presupuesto, "El identificador del presupuesto")
    estados_validos = {"borrador", "pendiente", "aprobado", "rechazado", "archivado"}
    estado_norm = str(nuevo_estado).strip().lower()
    if estado_norm not in estados_validos:
        raise ValueError(f"Estado '{nuevo_estado}' no válido. Permitidos: {', '.join(sorted(estados_validos))}.")

    try:
        presupuesto = db.session.get(Presupuesto, id_pres)
        if not presupuesto:
            raise ValueError("El presupuesto indicado no existe.")

        estado_actual = (presupuesto.estado or "borrador").lower()

        # Reglas de transición de estado:
        # 1. Presupuesto archivado es inmutable
        if estado_actual == "archivado" and estado_norm != "archivado":
            raise ValueError("No se puede modificar el estado de un presupuesto archivado.")

        # 2. Presupuesto aprobado no puede revertirse a borrador, pendiente ni rechazado
        if estado_actual == "aprobado" and estado_norm in ("borrador", "pendiente", "rechazado"):
            raise ValueError("Un presupuesto aprobado no puede revertirse a borrador, pendiente ni rechazado.")

        if estado_norm == "rechazado":
            if not motivo_rechazo or not str(motivo_rechazo).strip():
                raise ValueError("Debe especificar un motivo de rechazo al rechazar el presupuesto.")
            presupuesto.motivo_rechazo = str(motivo_rechazo).strip()
        else:
            if estado_norm != estado_actual:
                presupuesto.motivo_rechazo = None

        presupuesto.estado = estado_norm
        db.session.commit()
        return presupuesto
    except ValueError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al cambiar estado del presupuesto: {str(exc)}") from exc


def obtener_pdf_presupuesto(id_presupuesto):
    """Genera y retorna los bytes del PDF formal de un presupuesto."""
    from app.services.pdf_service import generar_pdf_presupuesto

    id_pres = _validar_identificador(id_presupuesto, "El identificador del presupuesto")
    presupuesto = db.session.get(Presupuesto, id_pres)
    if not presupuesto:
        raise ValueError("El presupuesto indicado no existe.")

    return generar_pdf_presupuesto(presupuesto)

