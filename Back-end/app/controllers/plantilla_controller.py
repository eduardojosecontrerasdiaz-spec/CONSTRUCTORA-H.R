from flask import jsonify, request, g
from app.services.plantilla_service import (
    listar_plantillas,
    obtener_plantilla_por_id,
    crear_plantilla,
    actualizar_plantilla,
    cambiar_estado_plantilla,
    agregar_o_actualizar_detalle_plantilla,
    eliminar_detalle_plantilla,
)


def _respuesta_error_plantilla(exc):
    mensaje = str(exc)
    if "no encontrada" in mensaje.lower() or "no existe" in mensaje.lower():
        return jsonify({"error": mensaje}), 404
    return jsonify({"error": mensaje}), 400


def api_listar_plantillas():
    """Lista todas las plantillas (opcionalmente incluyendo inactivas)."""
    try:
        incluir_inactivas = request.args.get("todas", "false").lower() in ("true", "1", "si")
        plantillas = listar_plantillas(incluir_inactivas=incluir_inactivas)
        return jsonify([p.to_dict() for p in plantillas]), 200
    except Exception as e:
        return jsonify({"error": f"Error al listar plantillas: {str(e)}"}), 500


def api_obtener_plantilla(id_plantilla):
    """Obtiene los detalles completos de una plantilla."""
    try:
        plantilla = obtener_plantilla_por_id(id_plantilla)
        return jsonify(plantilla.to_dict()), 200
    except ValueError as exc:
        return _respuesta_error_plantilla(exc)
    except Exception as e:
        return jsonify({"error": f"Error al consultar plantilla: {str(e)}"}), 500


def api_crear_plantilla():
    """Crea una nueva plantilla base (Jefe/Admin)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un objeto JSON."}), 400

    usuario = getattr(g, "current_user", None)
    id_usuario = usuario.id_usuario if usuario else 1

    try:
        plantilla = crear_plantilla(data, id_usuario=id_usuario)
        try:
            from app.services.auditoria_service import registrar_auditoria
            registrar_auditoria(
                id_usuario=id_usuario,
                accion="CREAR",
                entidad="plantilla",
                id_entidad=plantilla.id_plantilla,
                descripcion=f"Creación de plantilla: {plantilla.nombre}"
            )
        except Exception:
            pass
        return jsonify(plantilla.to_dict()), 201
    except ValueError as exc:
        return _respuesta_error_plantilla(exc)
    except Exception as exc:
        return jsonify({"error": f"Error interno al crear plantilla: {str(exc)}"}), 500


def api_actualizar_plantilla(id_plantilla):
    """Actualiza metadatos de una plantilla (Jefe/Admin)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un objeto JSON."}), 400

    try:
        plantilla = actualizar_plantilla(id_plantilla, data)
        return jsonify(plantilla.to_dict()), 200
    except ValueError as exc:
        return _respuesta_error_plantilla(exc)
    except Exception as exc:
        return jsonify({"error": f"Error interno al actualizar plantilla: {str(exc)}"}), 500


def api_cambiar_estado_plantilla(id_plantilla):
    """Activa o desactiva una plantilla (Jefe/Admin)."""
    data = request.get_json(silent=True) or {}
    if "estado" not in data:
        return jsonify({"error": "El campo 'estado' (booleano) es obligatorio."}), 400

    try:
        plantilla = cambiar_estado_plantilla(id_plantilla, data["estado"])
        return jsonify(plantilla.to_dict()), 200
    except ValueError as exc:
        return _respuesta_error_plantilla(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al cambiar estado de plantilla: {str(exc)}"}), 500


def api_agregar_detalle_plantilla(id_plantilla):
    """Agrega o actualiza un material y su rendimiento por m² en la plantilla."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un objeto JSON."}), 400

    try:
        detalle = agregar_o_actualizar_detalle_plantilla(id_plantilla, data)
        try:
            from app.services.auditoria_service import registrar_auditoria
            usuario = getattr(g, "current_user", None)
            id_usuario = usuario.id_usuario if usuario else 1
            registrar_auditoria(
                id_usuario=id_usuario,
                accion="AGREGAR_INSUMO",
                entidad="plantilla",
                id_entidad=int(id_plantilla),
                descripcion=f"Material ID {data.get('id_material')} asociado a plantilla #{id_plantilla} ({data.get('cantidad_por_m2')} por m²)"
            )
        except Exception:
            pass
        return jsonify(detalle.to_dict()), 201
    except ValueError as exc:
        return _respuesta_error_plantilla(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al agregar detalle a la plantilla: {str(exc)}"}), 500


def api_eliminar_detalle_plantilla(id_plantilla, id_detalle):
    """Elimina un material de la plantilla."""
    try:
        eliminar_detalle_plantilla(id_plantilla, id_detalle)
        try:
            from app.services.auditoria_service import registrar_auditoria
            usuario = getattr(g, "current_user", None)
            id_usuario = usuario.id_usuario if usuario else 1
            registrar_auditoria(
                id_usuario=id_usuario,
                accion="ELIMINAR_INSUMO",
                entidad="plantilla",
                id_entidad=int(id_plantilla),
                descripcion=f"Detalle ID {id_detalle} retirado de la plantilla #{id_plantilla}"
            )
        except Exception:
            pass
        return jsonify({"mensaje": f"Detalle {id_detalle} eliminado de la plantilla {id_plantilla}."}), 200
    except ValueError as exc:
        return _respuesta_error_plantilla(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al eliminar detalle de la plantilla: {str(exc)}"}), 500
