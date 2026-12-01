from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from app.config.database import db
from app.models.material import Material


def listar_materiales(buscar=None):
    query = Material.query.filter_by(estado=True)
    if buscar:
        termino = f"%{buscar.strip()}%"
        query = query.filter(
            (Material.nombre.ilike(termino)) |
            (Material.descripcion.ilike(termino)) |
            (Material.unidad_medida.ilike(termino))
        )
    return query.order_by(Material.nombre.asc()).all()


def obtener_material_por_id(id_material):
    try:
        id_num = int(id_material)
    except (ValueError, TypeError):
        raise ValueError("El identificador del material debe ser un número entero.")

    material = Material.query.get(id_num)
    if not material:
        raise ValueError(f"El material con ID {id_num} no existe.")
    return material


def crear_material(data):
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    nombre = str(data.get("nombre", "")).strip()
    if not nombre:
        raise ValueError("El nombre del material es obligatorio.")

    if Material.query.filter_by(nombre=nombre).first():
        raise ValueError(f"Ya existe un material con el nombre '{nombre}'.")

    unidad_medida = str(data.get("unidad_medida", "UN")).strip().upper()
    if not unidad_medida:
        raise ValueError("La unidad de medida es obligatoria.")

    try:
        precio = Decimal(str(data.get("precio_material", 0.0)))
        if precio < Decimal("0.00"):
            raise ValueError()
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("El precio del material debe ser un número decimal positivo o cero.")

    nuevo_material = Material(
        nombre=nombre,
        descripcion=data.get("descripcion", ""),
        unidad_medida=unidad_medida,
        precio_material=precio,
        estado=True,
        fecha_creacion=datetime.now(timezone.utc)
    )

    db.session.add(nuevo_material)
    db.session.commit()
    return nuevo_material


def actualizar_material(id_material, data):
    material = obtener_material_por_id(id_material)
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    if "nombre" in data:
        nombre = str(data["nombre"]).strip()
        if not nombre:
            raise ValueError("El nombre no puede estar vacío.")
        existente = Material.query.filter_by(nombre=nombre).first()
        if existente and existente.id_material != material.id_material:
            raise ValueError(f"Ya existe otro material con el nombre '{nombre}'.")
        material.nombre = nombre

    if "descripcion" in data:
        material.descripcion = str(data["descripcion"]).strip()

    if "unidad_medida" in data:
        unidad = str(data["unidad_medida"]).strip().upper()
        if not unidad:
            raise ValueError("La unidad de medida no puede estar vacía.")
        material.unidad_medida = unidad

    if "precio_material" in data:
        try:
            precio = Decimal(str(data["precio_material"]))
            if precio < Decimal("0.00"):
                raise ValueError()
            material.precio_material = precio
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("El precio debe ser un número válido mayor o igual a cero.")

    if "estado" in data:
        material.estado = bool(data["estado"])

    db.session.commit()
    return material


def eliminar_material(id_material):
    material = obtener_material_por_id(id_material)
    material.estado = False
    db.session.commit()
    return True


def guardar_material_desde_tienda(data):
    """Guarda o actualiza un insumo encontrado en vivo desde Easy o Homecenter dentro del catálogo base."""
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    nombre = str(data.get("nombre", "")).strip()
    if not nombre:
        raise ValueError("El nombre del material es obligatorio.")

    try:
        precio_val = data.get("precio_base") or data.get("precio") or data.get("precio_material") or 0.0
        precio_num = Decimal(str(precio_val))
        if precio_num < Decimal("0.00"):
            precio_num = Decimal("0.00")
    except (InvalidOperation, ValueError, TypeError):
        precio_num = Decimal("0.00")

    unidad = str(data.get("unidad") or data.get("unidad_medida", "UND")).strip().upper() or "UND"
    prov = str(data.get("proveedor", "Online")).strip()
    desc = str(data.get("descripcion", "")).strip() or f"Insumo importado desde tienda ({prov})"

    existente = Material.query.filter(Material.nombre.ilike(nombre)).first()
    if existente:
        if precio_num > Decimal("0.00"):
            existente.precio_material = precio_num
            db.session.commit()
        return existente

    nuevo = Material(
        nombre=nombre[:150],
        descripcion=desc[:500],
        unidad_medida=unidad[:50],
        precio_material=precio_num,
        estado=True
    )
    db.session.add(nuevo)
    db.session.commit()
    return nuevo

