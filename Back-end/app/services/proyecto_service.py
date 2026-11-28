from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from flask import g
from app.config.database import db
from app.models.proyecto import Proyecto
from app.models.cliente import Cliente
from app.models.usuario import Usuario

ROLES_ADMINISTRATIVOS = {"administrador", "jefe", "admin"}
ROLES_SUPERVISION = {"supervisor", "ingeniero"}


def _es_admin(usuario):
    if not usuario or not usuario.rol:
        return False
    return usuario.rol.nombre.strip().lower() in ROLES_ADMINISTRATIVOS


def _es_supervisor_o_ingeniero(usuario):
    if not usuario or not usuario.rol:
        return False
    return usuario.rol.nombre.strip().lower() in ROLES_SUPERVISION


ESTADOS_PROYECTO_VALIDOS = {
    "activo",
    "por-confirmar",
    "aprobado",
    "en_progreso",
    "completado",
    "inactivo",
    "cancelado"
}


def _validar_identificador_int(valor, nombre):
    if valor is None:
        return None
    try:
        val_int = int(valor)
        if val_int <= 0:
            raise ValueError()
        return val_int
    except (ValueError, TypeError):
        raise ValueError(f"{nombre} debe ser un número entero positivo.")


def _resolver_cliente(id_cliente_raw, cliente_nombre_raw):
    """
    Resuelve y valida la existencia del cliente asociado.
    Prioriza id_cliente y verifica integridad en base de datos.
    """
    id_cliente = _validar_identificador_int(id_cliente_raw, "El identificador del cliente (id_cliente)")

    if id_cliente is not None:
        cliente = db.session.get(Cliente, id_cliente)
        if not cliente:
            raise ValueError(f"El cliente con ID {id_cliente} no existe en el sistema.")
        return cliente.id_cliente, cliente.nombre

    # Si no se pasó id_cliente, intentar resolver por nombre textual si existe
    if cliente_nombre_raw and str(cliente_nombre_raw).strip():
        nombre_limpio = str(cliente_nombre_raw).strip()
        cliente_existente = Cliente.query.filter_by(nombre=nombre_limpio).first()
        if cliente_existente:
            return cliente_existente.id_cliente, cliente_existente.nombre
        raise ValueError(
            f"El cliente '{nombre_limpio}' no existe en el registro de clientes. "
            "Debe registrar el cliente o seleccionar un cliente existente mediante su identificador."
        )

    raise ValueError("El cliente asociado al proyecto es obligatorio.")


def listar_proyectos(estado=None, buscar=None, id_usuario=None):
    """Consulta proyectos con soporte para filtros de estado, búsqueda textual y usuario responsable."""
    query = Proyecto.query

    if estado and estado != "todos":
        query = query.filter(Proyecto.estado.ilike(f"%{estado.strip()}%"))

    if id_usuario:
        query = query.filter_by(id_usuario=id_usuario)

    if buscar:
        termino = f"%{buscar.strip()}%"
        query = query.outerjoin(Cliente, Proyecto.id_cliente == Cliente.id_cliente).filter(
            (Proyecto.nombre.ilike(termino)) |
            (Proyecto.cliente.ilike(termino)) |
            (Cliente.nombre.ilike(termino)) |
            (Proyecto.ubicacion.ilike(termino))
        )

    return query.order_by(Proyecto.id_proyecto.desc()).all()


def obtener_proyecto_por_id(id_proyecto):
    """Obtiene un proyecto por su identificador primario."""
    try:
        id_num = int(id_proyecto)
    except (ValueError, TypeError):
        raise ValueError("El identificador del proyecto debe ser un número entero válido.")

    proyecto = db.session.get(Proyecto, id_num)
    if not proyecto:
        raise ValueError(f"El proyecto con ID {id_num} no existe.")
    return proyecto


def crear_proyecto(data, usuario_autenticado=None):
    """
    Crea un proyecto validando relación con cliente, usuario responsable y límites de acceso.
    Si el usuario autenticado es Supervisor o Ingeniero:
      - NUNCA se le permite asignar el proyecto a otro usuario.
      - Se ignora o rechaza cualquier id_usuario ajeno.
    """
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    nombre = str(data.get("nombre", "")).strip()
    if not nombre:
        raise ValueError("El nombre del proyecto es obligatorio.")
    if len(nombre) < 2 or len(nombre) > 150:
        raise ValueError("El nombre del proyecto debe tener entre 2 y 150 caracteres.")

    # Resolución e integridad de relación con Cliente
    id_cliente_in = data.get("id_cliente")
    cliente_in = data.get("cliente")
    id_cliente, cliente_nombre = _resolver_cliente(id_cliente_in, cliente_in)

    # Identificación del usuario en sesión
    usuario_sesion = usuario_autenticado or getattr(g, "current_user", None)

    # Resolución del usuario responsable según rol
    id_usuario_in = data.get("id_usuario")
    if usuario_sesion and _es_supervisor_o_ingeniero(usuario_sesion):
        # Supervisores e Ingenieros SOLO pueden crear proyectos para sí mismos
        if id_usuario_in is not None and int(id_usuario_in) != usuario_sesion.id_usuario:
            raise PermissionError("No tiene autorización para crear proyectos asignados a otros usuarios.")
        id_usuario = usuario_sesion.id_usuario
    elif usuario_sesion and _es_admin(usuario_sesion):
        # Administradores pueden asignar a otro usuario o a sí mismos
        if id_usuario_in:
            id_usuario = _validar_identificador_int(id_usuario_in, "El identificador del usuario responsable")
            usuario_target = db.session.get(Usuario, id_usuario)
            if not usuario_target:
                raise ValueError(f"El usuario responsable con ID {id_usuario} no existe.")
            if not usuario_target.estado:
                raise ValueError(f"El usuario con ID {id_usuario} se encuentra inactivo.")
        else:
            id_usuario = usuario_sesion.id_usuario
    else:
        # Fallback para pruebas o sin usuario_sesion explícito
        if id_usuario_in:
            id_usuario = _validar_identificador_int(id_usuario_in, "El identificador del usuario responsable")
            usuario_target = db.session.get(Usuario, id_usuario)
            if not usuario_target or not usuario_target.estado:
                raise ValueError(f"El usuario con ID {id_usuario} no existe o está inactivo.")
        elif usuario_sesion:
            id_usuario = usuario_sesion.id_usuario
        else:
            raise ValueError("El usuario responsable del proyecto es obligatorio.")

    # Validación de área en m2
    area_m2_raw = data.get("area_m2", 0.0)
    try:
        if area_m2_raw is None or str(area_m2_raw).strip() == "":
            area_m2 = Decimal("0.00")
        else:
            area_m2 = Decimal(str(area_m2_raw))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("El área (m²) debe ser un número válido.")

    if area_m2 < Decimal("0.00"):
        raise ValueError("El área (m²) no puede ser negativa.")

    # Validación de estado
    estado = str(data.get("estado", "activo")).strip().lower()
    if estado not in ESTADOS_PROYECTO_VALIDOS:
        raise ValueError(
            f"Estado '{estado}' no válido. Opciones permitidas: {', '.join(sorted(ESTADOS_PROYECTO_VALIDOS))}."
        )

    descripcion = str(data.get("descripcion", "")).strip() or None
    ubicacion = str(data.get("ubicacion", "")).strip() or None

    try:
        nuevo_proyecto = Proyecto(
            id_usuario=id_usuario,
            id_cliente=id_cliente,
            nombre=nombre,
            cliente=cliente_nombre,
            descripcion=descripcion,
            ubicacion=ubicacion,
            area_m2=area_m2,
            estado=estado,
            fecha_creacion=datetime.now(timezone.utc)
        )
        db.session.add(nuevo_proyecto)
        db.session.commit()
        return nuevo_proyecto
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al guardar proyecto en la base de datos: {str(exc)}") from exc


def actualizar_proyecto(id_proyecto, data, usuario_autenticado=None):
    """
    Actualiza campos de un proyecto asegurando integridad referencial y permisos de propiedad.
    Si el usuario es Supervisor o Ingeniero:
      - Debe ser propietario del proyecto.
      - NO puede reasignar el id_usuario a otra persona.
    """
    proyecto = obtener_proyecto_por_id(id_proyecto)
    usuario_sesion = usuario_autenticado or getattr(g, "current_user", None)

    if usuario_sesion and _es_supervisor_o_ingeniero(usuario_sesion):
        if proyecto.id_usuario != usuario_sesion.id_usuario:
            raise PermissionError("No tiene autorización para modificar proyectos asignados a otros usuarios.")
        if "id_usuario" in data and int(data["id_usuario"]) != usuario_sesion.id_usuario:
            raise PermissionError("Un Supervisor o Ingeniero no puede transferir la propiedad del proyecto.")

    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la solicitud debe ser un objeto JSON.")

    if "nombre" in data:
        nombre = str(data["nombre"]).strip()
        if not nombre:
            raise ValueError("El nombre no puede estar vacío.")
        if len(nombre) < 2 or len(nombre) > 150:
            raise ValueError("El nombre debe tener entre 2 y 150 caracteres.")
        proyecto.nombre = nombre

    if "id_cliente" in data or "cliente" in data:
        id_cli_in = data.get("id_cliente")
        cli_in = data.get("cliente")
        id_cli, cli_nom = _resolver_cliente(id_cli_in, cli_in)
        proyecto.id_cliente = id_cli
        proyecto.cliente = cli_nom

    if "id_usuario" in data:
        if usuario_sesion and not _es_admin(usuario_sesion):
            raise PermissionError("Solo un Administrador o Jefe puede reasignar el responsable de un proyecto.")
        id_user = _validar_identificador_int(data["id_usuario"], "El identificador del usuario responsable")
        usuario = db.session.get(Usuario, id_user)
        if not usuario:
            raise ValueError(f"El usuario responsable con ID {id_user} no existe.")
        if not usuario.estado:
            raise ValueError(f"El usuario con ID {id_user} se encuentra inactivo.")
        proyecto.id_usuario = id_user

    if "descripcion" in data:
        proyecto.descripcion = str(data["descripcion"]).strip() or None

    if "ubicacion" in data:
        proyecto.ubicacion = str(data["ubicacion"]).strip() or None

    if "area_m2" in data:
        area_m2_raw = data["area_m2"]
        try:
            if area_m2_raw is None or str(area_m2_raw).strip() == "":
                area_m2 = Decimal("0.00")
            else:
                area_m2 = Decimal(str(area_m2_raw))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("El área (m²) debe ser un número válido.")

        if area_m2 < Decimal("0.00"):
            raise ValueError("El área (m²) no puede ser negativa.")
        proyecto.area_m2 = area_m2

    if "estado" in data:
        estado = str(data["estado"]).strip().lower()
        if estado not in ESTADOS_PROYECTO_VALIDOS:
            raise ValueError(
                f"Estado '{estado}' no válido. Opciones permitidas: {', '.join(sorted(ESTADOS_PROYECTO_VALIDOS))}."
            )
        proyecto.estado = estado

    try:
        db.session.commit()
        return proyecto
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al actualizar el proyecto en la base de datos: {str(exc)}") from exc


def desactivar_proyecto(id_proyecto, usuario_autenticado=None):
    """
    Desactiva lógicamente un proyecto (estado='inactivo').
    Verifica que el usuario tenga autorización sobre el proyecto.
    """
    proyecto = obtener_proyecto_por_id(id_proyecto)
    usuario_sesion = usuario_autenticado or getattr(g, "current_user", None)

    if usuario_sesion and _es_supervisor_o_ingeniero(usuario_sesion):
        if proyecto.id_usuario != usuario_sesion.id_usuario:
            raise PermissionError("No tiene autorización para desactivar proyectos asignados a otros usuarios.")

    proyecto.estado = "inactivo"
    try:
        db.session.commit()
        return proyecto
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al desactivar el proyecto: {str(exc)}") from exc


def eliminar_proyecto(id_proyecto, usuario_autenticado=None):
    """
    Eliminación física protegida.
    Si el proyecto tiene presupuestos asociados, bloquea el borrado y exige desactivación lógica.
    Solo administradores pueden eliminar proyectos físicamente.
    """
    proyecto = obtener_proyecto_por_id(id_proyecto)
    usuario_sesion = usuario_autenticado or getattr(g, "current_user", None)

    if usuario_sesion and not _es_admin(usuario_sesion):
        raise PermissionError("Solo un Administrador o Jefe puede eliminar proyectos.")

    from app.models.presupuesto import Presupuesto
    total_presupuestos = Presupuesto.query.filter_by(id_proyecto=proyecto.id_proyecto).count()
    if total_presupuestos > 0:
        raise ValueError(
            f"El proyecto tiene {total_presupuestos} presupuestos asociados y contiene información histórica. "
            "Para preservar la integridad contable debe desactivarlo o archivarlo en lugar de la eliminación física."
        )

    try:
        db.session.delete(proyecto)
        db.session.commit()
        return True
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al eliminar el proyecto: {str(exc)}") from exc
