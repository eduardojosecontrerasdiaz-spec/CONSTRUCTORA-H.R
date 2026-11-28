import re
from datetime import datetime, timezone
from app.config.database import db
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto


TIPOS_DOCUMENTO_VALIDOS = {"CC", "NIT", "CE", "DNI", "PASAPORTE"}
TIPOS_CLIENTE_VALIDOS = {"persona", "empresa"}


def _validar_datos_cliente(data, id_cliente_actual=None):
    """Valida minuciosamente los campos obligatorios y opcionales del cliente."""
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    nombre = str(data.get("nombre", "")).strip()
    if not nombre:
        raise ValueError("El nombre del cliente es obligatorio y no puede estar vacío.")
    if len(nombre) < 2 or len(nombre) > 150:
        raise ValueError("El nombre del cliente debe tener entre 2 y 150 caracteres.")

    # Validación de número de documento
    numero_documento_raw = data.get("numero_documento")
    if numero_documento_raw is None or str(numero_documento_raw).strip() == "":
        raise ValueError("El número de documento de identidad es obligatorio.")

    numero_documento = str(numero_documento_raw).strip()
    if numero_documento.upper() in ("S/D", "SD", "SIN DOCUMENTO"):
        raise ValueError("No se permite 'S/D' como número de documento. Ingrese un documento válido.")

    if not re.match(r"^[A-Za-z0-9\.\-_]{3,50}$", numero_documento):
        raise ValueError("El número de documento debe contener entre 3 y 50 caracteres alfanuméricos válidos.")

    # Prevención de documentos duplicados
    query_doc = Cliente.query.filter_by(numero_documento=numero_documento)
    if id_cliente_actual:
        query_doc = query_doc.filter(Cliente.id_cliente != id_cliente_actual)
    existente = query_doc.first()
    if existente:
        raise ValueError(f"Ya existe un cliente registrado con el número de documento '{numero_documento}'.")

    # Tipo de documento
    tipo_documento = str(data.get("tipo_documento", "CC")).strip().upper()
    if tipo_documento not in TIPOS_DOCUMENTO_VALIDOS:
        raise ValueError(f"Tipo de documento inválido. Permitidos: {', '.join(sorted(TIPOS_DOCUMENTO_VALIDOS))}.")

    # Tipo de cliente
    tipo_cliente = str(data.get("tipo_cliente", "persona")).strip().lower()
    if tipo_cliente not in TIPOS_CLIENTE_VALIDOS:
        raise ValueError(f"Tipo de cliente inválido. Debe ser 'persona' o 'empresa'.")

    # Correo electrónico opcional
    correo = data.get("correo")
    if correo is not None and str(correo).strip() != "":
        correo_limpio = str(correo).strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", correo_limpio):
            raise ValueError("El formato del correo electrónico proporcionado no es válido.")
    else:
        correo_limpio = None

    # Teléfono opcional
    telefono = data.get("telefono")
    if telefono is not None and str(telefono).strip() != "":
        telefono_limpio = str(telefono).strip()
        if not re.match(r"^[\+]?[0-9\s\-\(\)]{7,25}$", telefono_limpio):
            raise ValueError("El teléfono debe tener entre 7 y 25 caracteres numéricos y símbolos permitidos (+, -, ()).")
    else:
        telefono_limpio = None

    estado = str(data.get("estado", "activo")).strip().lower()
    if estado not in ("activo", "inactivo"):
        estado = "activo"

    return {
        "nombre": nombre,
        "tipo_cliente": tipo_cliente,
        "tipo_documento": tipo_documento,
        "numero_documento": numero_documento,
        "telefono": telefono_limpio,
        "correo": correo_limpio,
        "direccion": str(data.get("direccion", "")).strip() or None,
        "ciudad": str(data.get("ciudad", "")).strip() or None,
        "estado": estado,
        "notas": str(data.get("notas", "")).strip() or None,
        "id_usuario": data.get("id_usuario"),
    }


def listar_clientes(estado=None, buscar=None):
    """Consulta clientes activos e inactivos con filtrado."""
    query = Cliente.query

    if estado and estado != "todos":
        query = query.filter_by(estado=estado.strip().lower())

    if buscar:
        termino = f"%{buscar.strip()}%"
        query = query.filter(
            (Cliente.nombre.ilike(termino)) |
            (Cliente.numero_documento.ilike(termino)) |
            (Cliente.correo.ilike(termino)) |
            (Cliente.telefono.ilike(termino)) |
            (Cliente.ciudad.ilike(termino))
        )

    return query.order_by(Cliente.id_cliente.desc()).all()


def obtener_cliente_por_id(id_cliente):
    """Recupera un cliente por su ID numérico."""
    try:
        id_num = int(id_cliente)
    except (ValueError, TypeError):
        raise ValueError("El identificador del cliente debe ser un número entero válido.")

    cliente = db.session.get(Cliente, id_num)
    if not cliente:
        raise ValueError(f"El cliente con ID {id_num} no existe.")
    return cliente


def crear_cliente(data):
    """Registra un nuevo cliente con validaciones estrictas y transacción segura."""
    validados = _validar_datos_cliente(data)

    try:
        nuevo_cliente = Cliente(
            id_usuario=validados["id_usuario"],
            nombre=validados["nombre"],
            tipo_cliente=validados["tipo_cliente"],
            tipo_documento=validados["tipo_documento"],
            numero_documento=validados["numero_documento"],
            telefono=validados["telefono"],
            correo=validados["correo"],
            direccion=validados["direccion"],
            ciudad=validados["ciudad"],
            estado=validados["estado"],
            notas=validados["notas"],
            fecha_creacion=datetime.now(timezone.utc)
        )
        db.session.add(nuevo_cliente)
        db.session.commit()
        return nuevo_cliente
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al registrar cliente en la base de datos: {str(exc)}") from exc


def actualizar_cliente(id_cliente, data):
    """Actualiza datos de un cliente existente con validación de no duplicidad."""
    cliente = obtener_cliente_por_id(id_cliente)
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    # Fusionar datos actuales con entrantes para validar consistencia
    datos_completos = {
        "nombre": data.get("nombre", cliente.nombre),
        "tipo_cliente": data.get("tipo_cliente", cliente.tipo_cliente),
        "tipo_documento": data.get("tipo_documento", cliente.tipo_documento),
        "numero_documento": data.get("numero_documento", cliente.numero_documento),
        "telefono": data.get("telefono", cliente.telefono),
        "correo": data.get("correo", cliente.correo),
        "direccion": data.get("direccion", cliente.direccion),
        "ciudad": data.get("ciudad", cliente.ciudad),
        "estado": data.get("estado", cliente.estado),
        "notas": data.get("notas", cliente.notas),
        "id_usuario": data.get("id_usuario", cliente.id_usuario),
    }

    validados = _validar_datos_cliente(datos_completos, id_cliente_actual=cliente.id_cliente)

    try:
        cliente.nombre = validados["nombre"]
        cliente.tipo_cliente = validados["tipo_cliente"]
        cliente.tipo_documento = validados["tipo_documento"]
        cliente.numero_documento = validados["numero_documento"]
        cliente.telefono = validados["telefono"]
        cliente.correo = validados["correo"]
        cliente.direccion = validados["direccion"]
        cliente.ciudad = validados["ciudad"]
        cliente.estado = validados["estado"]
        cliente.notas = validados["notas"]
        if validados["id_usuario"] is not None:
            cliente.id_usuario = validados["id_usuario"]

        db.session.commit()
        return cliente
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al actualizar cliente en la base de datos: {str(exc)}") from exc


def desactivar_cliente(id_cliente):
    """Desactiva lógicamente un cliente sin eliminar sus registros históricos."""
    cliente = obtener_cliente_por_id(id_cliente)
    try:
        cliente.estado = "inactivo"
        db.session.commit()
        return cliente
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al desactivar cliente: {str(exc)}") from exc


def activar_cliente(id_cliente):
    """Reactiva un cliente previamente inactivado."""
    cliente = obtener_cliente_por_id(id_cliente)
    try:
        cliente.estado = "activo"
        db.session.commit()
        return cliente
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al activar cliente: {str(exc)}") from exc


def eliminar_cliente(id_cliente):
    """
    Eliminación segura: Prioriza la integridad referencial.
    Impide el borrado físico si el cliente tiene proyectos o históricos asociados,
    forzando la desactivación lógica para preservar la trazabilidad.
    """
    cliente = obtener_cliente_por_id(id_cliente)

    proyectos_asociados = Proyecto.query.filter(
        (Proyecto.id_cliente == cliente.id_cliente) |
        (Proyecto.cliente == cliente.nombre)
    ).count()

    if proyectos_asociados > 0:
        raise ValueError(
            f"No se puede eliminar físicamente el cliente '{cliente.nombre}' porque tiene {proyectos_asociados} "
            "proyecto(s) histórico(s) asociado(s). Utilice la desactivación lógica para mantener la integridad."
        )

    try:
        db.session.delete(cliente)
        db.session.commit()
        return True
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al eliminar cliente de la base de datos: {str(exc)}") from exc
