from flask import jsonify, request
from app.models.auditoria import Auditoria


def _formatear_auditoria(a):
    return {
        "id_auditoria": a.id_auditoria,
        "id_usuario": a.id_usuario,
        "usuario": f"{a.usuario.nombre} {a.usuario.apellido}".strip() if a.usuario else "N/A",
        "accion": a.accion,
        "entidad": a.entidad,
        "id_entidad": a.id_entidad,
        "descripcion": a.descripcion,
        "fecha": a.fecha.isoformat() if a.fecha else None,
    }


def api_listar_auditorias():
    """Consulta la bitácora de auditoría del sistema con soporte para filtros."""
    try:
        query = Auditoria.query

        entidad = request.args.get("entidad")
        if entidad:
            query = query.filter(Auditoria.entidad.ilike(f"%{entidad.strip()}%"))

        accion = request.args.get("accion")
        if accion:
            query = query.filter(Auditoria.accion.ilike(f"%{accion.strip()}%"))

        id_usuario = request.args.get("id_usuario")
        if id_usuario:
            query = query.filter_by(id_usuario=int(id_usuario))

        limite = request.args.get("limite", 100)
        try:
            limite = min(int(limite), 500)
        except ValueError:
            limite = 100

        registros = query.order_by(Auditoria.id_auditoria.desc()).limit(limite).all()
        return jsonify([_formatear_auditoria(r) for r in registros]), 200
    except Exception as exc:
        return jsonify({"error": f"Error al consultar auditorías: {str(exc)}"}), 500


def api_obtener_auditoria(id_auditoria):
    """Obtiene un registro específico de auditoría."""
    try:
        reg = Auditoria.query.get(int(id_auditoria))
        if not reg:
            return jsonify({"error": f"Registro de auditoría {id_auditoria} no encontrado."}), 404
        return jsonify(_formatear_auditoria(reg)), 200
    except ValueError:
        return jsonify({"error": "El ID de auditoría debe ser un número entero."}), 400
    except Exception as exc:
        return jsonify({"error": f"Error al consultar auditoría: {str(exc)}"}), 500
