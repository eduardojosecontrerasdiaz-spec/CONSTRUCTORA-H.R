from flask import jsonify, request, g
from app.services.notificacion_service import (
    listar_notificaciones,
    obtener_notificacion,
    marcar_como_leida,
    marcar_todas_como_leidas,
    contar_no_leidas,
)


def _formatear_notificacion(n):
    return {
        "id_notificacion": n.id_notificacion,
        "id_usuario": n.id_usuario,
        "tipo": n.tipo,
        "mensaje": n.mensaje,
        "canal": n.canal,
        "leida": n.estado,
        "fecha_creacion": n.fecha_creacion.isoformat() if n.fecha_creacion else None,
    }


def api_listar_notificaciones():
    """Lista las notificaciones del usuario autenticado."""
    usuario = getattr(g, "current_user", None)
    if not usuario:
        return jsonify({"error": "Usuario no autenticado."}), 401

    solo_no_leidas = request.args.get("no_leidas", "false").lower() in ("true", "1", "si")
    try:
        notifs = listar_notificaciones(usuario.id_usuario, solo_no_leidas=solo_no_leidas)
        return jsonify([_formatear_notificacion(n) for n in notifs]), 200
    except Exception as exc:
        return jsonify({"error": f"Error al listar notificaciones: {str(exc)}"}), 500


def api_obtener_notificacion(id_notificacion):
    """Consulta una notificación específica del usuario autenticado."""
    usuario = getattr(g, "current_user", None)
    if not usuario:
        return jsonify({"error": "Usuario no autenticado."}), 401

    try:
        notif = obtener_notificacion(id_notificacion, usuario.id_usuario)
        return jsonify(_formatear_notificacion(notif)), 200
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        return jsonify({"error": f"Error al consultar notificación: {str(exc)}"}), 500


def api_marcar_leida(id_notificacion):
    """Marca una notificación como leída."""
    usuario = getattr(g, "current_user", None)
    if not usuario:
        return jsonify({"error": "Usuario no autenticado."}), 401

    try:
        notif = marcar_como_leida(id_notificacion, usuario.id_usuario)
        return jsonify(_formatear_notificacion(notif)), 200
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        return jsonify({"error": f"Error al marcar notificación: {str(exc)}"}), 500


def api_marcar_todas_leidas():
    """Marca todas las notificaciones pendientes del usuario como leídas."""
    usuario = getattr(g, "current_user", None)
    if not usuario:
        return jsonify({"error": "Usuario no autenticado."}), 401

    try:
        actualizadas = marcar_todas_como_leidas(usuario.id_usuario)
        return jsonify({"mensaje": f"{actualizadas} notificaciones marcadas como leídas."}), 200
    except Exception as exc:
        return jsonify({"error": f"Error al actualizar notificaciones: {str(exc)}"}), 500


def api_contar_no_leidas():
    """Retorna el conteo de notificaciones sin leer del usuario."""
    usuario = getattr(g, "current_user", None)
    if not usuario:
        return jsonify({"error": "Usuario no autenticado."}), 401

    try:
        total = contar_no_leidas(usuario.id_usuario)
        return jsonify({"no_leidas": total}), 200
    except Exception as exc:
        return jsonify({"error": f"Error al contar notificaciones: {str(exc)}"}), 500
