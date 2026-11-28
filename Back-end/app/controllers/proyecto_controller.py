from flask import request, jsonify, g
from marshmallow import ValidationError
from app.services.proyecto_service import (
    listar_proyectos,
    obtener_proyecto_por_id,
    crear_proyecto,
    actualizar_proyecto,
    desactivar_proyecto,
    eliminar_proyecto,
    _es_admin,
    _es_supervisor_o_ingeniero
)
from app.schemas.proyecto_schema import ProyectoSchema

proyecto_schema = ProyectoSchema()
proyectos_schema = ProyectoSchema(many=True)


def _formatear_error_proyecto(exc):
    mensaje = str(exc)
    if "no existe" in mensaje.lower():
        return jsonify({"error": mensaje}), 404
    return jsonify({"error": mensaje}), 400


def _comprobar_permiso_proyecto(proyecto):
    """
    Verifica que el usuario autenticado tenga permiso sobre el proyecto.
    - Administrador / Jefe: Acceso total.
    - Supervisor / Ingeniero / Operador: Solo proyectos asignados a su id_usuario.
    - Sin rol / No autenticado: Denegación por defecto (403).
    """
    from flask import current_app
    if current_app.config.get("LOGIN_DISABLED", False):
        return

    usuario = getattr(g, "current_user", None)
    if not usuario or not usuario.rol:
        raise PermissionError("Acceso denegado: Usuario no autenticado o sin rol asignado.")
    if _es_admin(usuario):
        return
    if _es_supervisor_o_ingeniero(usuario) or (usuario.rol and usuario.rol.nombre.strip().lower() == "operador"):
        if proyecto.id_usuario != usuario.id_usuario:
            raise PermissionError("No tiene autorización para consultar o modificar proyectos de otros usuarios.")
        return
    raise PermissionError("Acceso no autorizado para su rol.")


def api_listar_proyectos():
    """Lista proyectos con soporte para filtros por estado, búsqueda y rol."""
    from flask import current_app
    usuario = getattr(g, "current_user", None)

    if not current_app.config.get("LOGIN_DISABLED", False):
        if not usuario or not usuario.rol:
            return jsonify({"error": "Acceso denegado: Usuario no autenticado o sin rol asignado."}), 403

    estado = request.args.get("estado")
    buscar = request.args.get("buscar")

    # Si no es Administrador o Jefe, aislar estrictamente por los proyectos asignados
    id_usuario_filtro = None
    if usuario and usuario.rol:
        if not _es_admin(usuario):
            id_usuario_filtro = usuario.id_usuario

    try:
        proyectos = listar_proyectos(estado=estado, buscar=buscar, id_usuario=id_usuario_filtro)
        return jsonify([p.to_dict() for p in proyectos]), 200
    except Exception as e:
        return jsonify({"error": f"Error al listar proyectos: {str(e)}"}), 500


def api_obtener_proyecto(id_proyecto):
    """Consulta detalles de un proyecto por su ID."""
    try:
        proyecto = obtener_proyecto_por_id(id_proyecto)
        _comprobar_permiso_proyecto(proyecto)
        return jsonify(proyecto.to_dict()), 200
    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except ValueError as e:
        return _formatear_error_proyecto(e)
    except Exception as e:
        return jsonify({"error": f"Error al obtener proyecto: {str(e)}"}), 500


def api_crear_proyecto():
    """Crea un proyecto validando datos del cliente e identidad del responsable."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    # Validación formal mediante Marshmallow
    try:
        validated_data = proyecto_schema.load(data)
    except ValidationError as err:
        return jsonify({"error": "Error de validación", "detalles": err.messages}), 422

    usuario_autenticado = getattr(g, "current_user", None)

    try:
        proyecto = crear_proyecto(validated_data, usuario_autenticado=usuario_autenticado)
        return jsonify(proyecto.to_dict()), 201
    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except ValueError as e:
        return _formatear_error_proyecto(e)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Error interno al crear proyecto: {str(e)}"}), 500


def api_actualizar_proyecto(id_proyecto):
    """Actualiza datos del proyecto verificando permisos de acceso."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    # Validación formal parcial mediante Marshmallow
    try:
        validated_data = proyecto_schema.load(data, partial=True)
    except ValidationError as err:
        return jsonify({"error": "Error de validación", "detalles": err.messages}), 422

    try:
        proyecto_existente = obtener_proyecto_por_id(id_proyecto)
        _comprobar_permiso_proyecto(proyecto_existente)

        usuario_autenticado = getattr(g, "current_user", None)
        proyecto = actualizar_proyecto(id_proyecto, validated_data, usuario_autenticado=usuario_autenticado)
        return jsonify(proyecto.to_dict()), 200
    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except ValueError as e:
        return _formatear_error_proyecto(e)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Error interno al actualizar proyecto: {str(e)}"}), 500


def api_desactivar_proyecto(id_proyecto):
    """Desactiva lógicamente un proyecto."""
    try:
        proyecto_existente = obtener_proyecto_por_id(id_proyecto)
        _comprobar_permiso_proyecto(proyecto_existente)

        usuario_autenticado = getattr(g, "current_user", None)
        proyecto = desactivar_proyecto(id_proyecto, usuario_autenticado=usuario_autenticado)
        return jsonify({
            "mensaje": f"Proyecto '{proyecto.nombre}' desactivado exitosamente.",
            "proyecto": proyecto.to_dict()
        }), 200
    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except ValueError as e:
        return _formatear_error_proyecto(e)
    except Exception as e:
        return jsonify({"error": f"Error al desactivar proyecto: {str(e)}"}), 500


def api_eliminar_proyecto(id_proyecto):
    """Elimina físicamente el proyecto si no tiene registros históricos."""
    try:
        proyecto_existente = obtener_proyecto_por_id(id_proyecto)
        _comprobar_permiso_proyecto(proyecto_existente)

        usuario_autenticado = getattr(g, "current_user", None)
        eliminar_proyecto(id_proyecto, usuario_autenticado=usuario_autenticado)
        return jsonify({"mensaje": f"Proyecto {id_proyecto} eliminado correctamente."}), 200
    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except ValueError as e:
        return _formatear_error_proyecto(e)
    except Exception as e:
        return jsonify({"error": f"Error al eliminar proyecto: {str(e)}"}), 500
