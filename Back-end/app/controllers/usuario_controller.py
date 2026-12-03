from flask import jsonify, request
from app.services.usuario_service import (
    listar_usuarios,
    obtener_usuario_por_id,
    crear_usuario_admin,
    actualizar_usuario_admin,
    cambiar_estado_usuario,
)


def _respuesta_error_usuario(exc):
    mensaje = str(exc)
    if "no encontrado" in mensaje.lower() or "no existe" in mensaje.lower():
        return jsonify({"error": mensaje}), 404
    return jsonify({"error": mensaje}), 400


def api_listar_usuarios():
    """Lista todos los usuarios (Administrador / Jefe)."""
    try:
        estado = request.args.get("estado")
        id_rol = request.args.get("id_rol")
        usuarios = listar_usuarios(estado=estado, id_rol=id_rol)
        return jsonify([u.to_dict() for u in usuarios]), 200
    except Exception as exc:
        return jsonify({"error": f"Error al listar usuarios: {str(exc)}"}), 500


def api_obtener_usuario(id_usuario):
    """Consulta un usuario por ID."""
    try:
        usuario = obtener_usuario_por_id(id_usuario)
        return jsonify(usuario.to_dict()), 200
    except ValueError as exc:
        return _respuesta_error_usuario(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al consultar usuario: {str(exc)}"}), 500


def api_crear_usuario():
    """Crea un usuario administrativamente con rol específico."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo debe ser un objeto JSON."}), 400

    try:
        usuario = crear_usuario_admin(data)
        return jsonify(usuario.to_dict()), 201
    except ValueError as exc:
        return _respuesta_error_usuario(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al crear usuario: {str(exc)}"}), 500


def api_actualizar_usuario(id_usuario):
    """Actualiza datos y rol de un usuario."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo debe ser un objeto JSON."}), 400

    try:
        usuario = actualizar_usuario_admin(id_usuario, data)
        return jsonify(usuario.to_dict()), 200
    except ValueError as exc:
        return _respuesta_error_usuario(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al actualizar usuario: {str(exc)}"}), 500


def api_cambiar_estado_usuario(id_usuario):
    """Activa o desactiva la cuenta de un usuario."""
    data = request.get_json(silent=True) or {}
    if "estado" not in data:
        return jsonify({"error": "El campo 'estado' (booleano) es obligatorio."}), 400

    try:
        usuario = cambiar_estado_usuario(id_usuario, data["estado"])
        return jsonify(usuario.to_dict()), 200
    except ValueError as exc:
        return _respuesta_error_usuario(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al cambiar estado de usuario: {str(exc)}"}), 500
