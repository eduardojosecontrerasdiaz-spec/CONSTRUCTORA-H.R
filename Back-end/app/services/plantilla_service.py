from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from app.config.database import db
from app.models.plantilla import Plantilla
from app.models.detalle_plantilla import DetallePlantilla
from app.models.material import Material


DOS_DECIMALES = Decimal("0.01")
CUATRO_DECIMALES = Decimal("0.0001")


def _to_decimal(valor, nombre, decimales=DOS_DECIMALES):
    try:
        d = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} debe ser un valor numérico válido.")
    if not d.is_finite() or d < 0:
        raise ValueError(f"{nombre} debe ser un valor numérico no negativo.")
    return d.quantize(decimales, rounding=ROUND_HALF_UP)


def listar_plantillas(incluir_inactivas=False):
    """Lista las plantillas disponibles."""
    query = Plantilla.query
    if not incluir_inactivas:
        query = query.filter_by(estado=True)
    return query.order_by(Plantilla.id_plantilla.desc()).all()


def obtener_plantilla_por_id(id_plantilla):
    """Obtiene una plantilla por su ID con todos sus detalles."""
    try:
        id_p = int(id_plantilla)
    except (ValueError, TypeError):
        raise ValueError("El identificador de la plantilla debe ser un número entero.")

    plantilla = db.session.get(Plantilla, id_p)
    if not plantilla:
        raise ValueError(f"Plantilla con ID {id_p} no encontrada.")
    return plantilla


def crear_plantilla(data, id_usuario):
    """Crea una nueva plantilla base de cálculo por m²."""
    if not isinstance(data, dict):
        raise ValueError("Los datos de la plantilla deben ser un objeto JSON.")

    nombre = data.get("nombre")
    if not nombre or not str(nombre).strip():
        raise ValueError("El nombre de la plantilla es obligatorio.")
    nombre = str(nombre).strip()
    if len(nombre) > 150:
        raise ValueError("El nombre de la plantilla no puede superar los 150 caracteres.")

    # Verificar unicidad
    existente = Plantilla.query.filter_by(nombre=nombre).first()
    if existente:
        raise ValueError(f"Ya existe una plantilla con el nombre '{nombre}'.")

    descripcion = data.get("descripcion")
    if descripcion:
        descripcion = str(descripcion).strip()
        if len(descripcion) > 500:
            raise ValueError("La descripción no puede superar los 500 caracteres.")

    try:
        plantilla = Plantilla(
            id_usuario=id_usuario,
            nombre=nombre,
            descripcion=descripcion,
            estado=True
        )
        db.session.add(plantilla)
        db.session.flush()

        # Si se envían detalles iniciales
        detalles_data = data.get("detalles") or []
        for item in detalles_data:
            id_material = int(item.get("id_material"))
            material = db.session.get(Material, id_material)
            if not material:
                raise ValueError(f"El material con ID {id_material} no existe.")

            cant = _to_decimal(item.get("cantidad"), "La cantidad/rendimiento por m²", CUATRO_DECIMALES)
            if cant <= 0:
                raise ValueError("La cantidad por m² debe ser mayor que cero.")

            prec = item.get("precio_unitario")
            if prec is not None:
                precio = _to_decimal(prec, "El precio unitario", DOS_DECIMALES)
            else:
                precio = Decimal(str(material.precio_material or 0)).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

            subt = (cant * precio).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

            detalle = DetallePlantilla(
                id_plantilla=plantilla.id_plantilla,
                id_material=id_material,
                cantidad=cant,
                precio_unitario=precio,
                subtotal=subt
            )
            db.session.add(detalle)

        db.session.commit()
        return plantilla
    except ValueError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al guardar la plantilla: {str(exc)}") from exc


def actualizar_plantilla(id_plantilla, data):
    """Actualiza metadatos de una plantilla (nombre, descripción, estado)."""
    plantilla = obtener_plantilla_por_id(id_plantilla)

    if not isinstance(data, dict):
        raise ValueError("Los datos de actualización deben ser un diccionario.")

    if "nombre" in data:
        nuevo_nombre = str(data["nombre"]).strip()
        if not nuevo_nombre:
            raise ValueError("El nombre de la plantilla no puede estar vacío.")
        if len(nuevo_nombre) > 150:
            raise ValueError("El nombre no puede superar los 150 caracteres.")
        if nuevo_nombre != plantilla.nombre:
            duplicado = Plantilla.query.filter_by(nombre=nuevo_nombre).first()
            if duplicado:
                raise ValueError(f"Ya existe otra plantilla con el nombre '{nuevo_nombre}'.")
            plantilla.nombre = nuevo_nombre

    if "descripcion" in data:
        desc = data["descripcion"]
        if desc is not None:
            desc = str(desc).strip()
            if len(desc) > 500:
                raise ValueError("La descripción no puede superar los 500 caracteres.")
        plantilla.descripcion = desc

    if "estado" in data:
        plantilla.estado = bool(data["estado"])

    try:
        db.session.commit()
        return plantilla
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al actualizar la plantilla: {str(exc)}") from exc


def cambiar_estado_plantilla(id_plantilla, nuevo_estado):
    """Activa o desactiva una plantilla."""
    plantilla = obtener_plantilla_por_id(id_plantilla)
    plantilla.estado = bool(nuevo_estado)
    db.session.commit()
    return plantilla


def agregar_o_actualizar_detalle_plantilla(id_plantilla, data):
    """Agrega o actualiza un material en la plantilla."""
    plantilla = obtener_plantilla_por_id(id_plantilla)

    id_material = data.get("id_material")
    if not id_material:
        raise ValueError("El identificador del material (id_material) es obligatorio.")
    id_material = int(id_material)

    material = db.session.get(Material, id_material)
    if not material:
        raise ValueError(f"El material con ID {id_material} no existe.")

    cant = _to_decimal(data.get("cantidad"), "La cantidad/rendimiento por m²", CUATRO_DECIMALES)
    if cant <= 0:
        raise ValueError("La cantidad por m² debe ser mayor que cero.")

    prec = data.get("precio_unitario")
    if prec is not None:
        precio = _to_decimal(prec, "El precio unitario", DOS_DECIMALES)
    else:
        precio = Decimal(str(material.precio_material or 0)).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

    subt = (cant * precio).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

    # Buscar si ya existe el material en la plantilla
    detalle = DetallePlantilla.query.filter_by(
        id_plantilla=plantilla.id_plantilla,
        id_material=id_material
    ).first()

    if detalle:
        detalle.cantidad = cant
        detalle.precio_unitario = precio
        detalle.subtotal = subt
    else:
        detalle = DetallePlantilla(
            id_plantilla=plantilla.id_plantilla,
            id_material=id_material,
            cantidad=cant,
            precio_unitario=precio,
            subtotal=subt
        )
        db.session.add(detalle)

    db.session.commit()
    return detalle


def eliminar_detalle_plantilla(id_plantilla, id_detalle_plantilla):
    """Elimina una partida/material de la plantilla."""
    plantilla = obtener_plantilla_por_id(id_plantilla)

    detalle = db.session.get(DetallePlantilla, int(id_detalle_plantilla))
    if not detalle or detalle.id_plantilla != plantilla.id_plantilla:
        raise ValueError("El detalle indicado no existe en esta plantilla.")

    db.session.delete(detalle)
    db.session.commit()
    return True
