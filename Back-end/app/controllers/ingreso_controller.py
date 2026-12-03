from decimal import Decimal
from flask import jsonify, request, g, current_app
from app.config.database import db
from app.models.ingreso import Ingreso
from app.models.proyecto import Proyecto
from app.services.proyecto_service import _es_admin, _es_supervisor_o_ingeniero


def _formatear_ingreso(item):
    return {
        "id_ingreso": item.id_ingreso,
        "id_proyecto": item.id_proyecto,
        "proyecto": item.proyecto.nombre if item.proyecto else None,
        "concepto": item.concepto,
        "monto": float(item.monto),
        "fecha": item.fecha.isoformat() if item.fecha else None,
        "estado": item.estado,
    }


def _comprobar_autorizacion_financiera(id_proyecto=None, proyecto=None):
    """
    Valida autorización por rol y asignación de proyecto para operaciones financieras de ingresos.
    - Administrador y Jefe: Consultan y administran todos los proyectos.
    - Supervisor e Ingeniero: Únicamente consultan y registran en sus proyectos asignados.
    - Operador y roles sin permiso: Bloqueados con HTTP 403.
    - Sin usuario o sin rol: HTTP 403 (o 401 si falta token).
    """
    if current_app.config.get("LOGIN_DISABLED", False):
        return None, None

    usuario = getattr(g, "current_user", None)
    if not usuario or not usuario.rol:
        return None, (jsonify({"error": "Acceso denegado: Usuario no autenticado o sin rol asignado."}), 403)

    # El rol Operador y otros roles no administrativos ni técnicos quedan estrictamente bloqueados
    if not _es_admin(usuario) and not _es_supervisor_o_ingeniero(usuario):
        return None, (jsonify({"error": "Acceso denegado: Su rol no tiene autorización para operaciones financieras."}), 403)

    if id_proyecto or proyecto:
        proy = proyecto or db.session.get(Proyecto, int(id_proyecto))
        if not proy:
            return None, (jsonify({"error": "El proyecto especificado no existe."}), 404)

        if _es_supervisor_o_ingeniero(usuario) and not _es_admin(usuario):
            if proy.id_usuario != usuario.id_usuario:
                return None, (jsonify({"error": "No tiene autorización para operar ingresos en proyectos ajenos."}), 403)
        return proy, None

    return None, None


def api_listar_ingresos(id_proyecto=None):
    """Lista ingresos financieros registrados respetando la matriz estricta de autorización."""
    proy, error_resp = _comprobar_autorizacion_financiera(id_proyecto=id_proyecto)
    if error_resp:
        return error_resp

    usuario = getattr(g, "current_user", None)
    try:
        query = Ingreso.query.join(Proyecto)
        if id_proyecto:
            query = query.filter(Ingreso.id_proyecto == int(id_proyecto))
        elif usuario and _es_supervisor_o_ingeniero(usuario) and not _es_admin(usuario):
            # Filtrado estricto en listado global: solo proyectos propios del supervisor/ingeniero
            query = query.filter(Proyecto.id_usuario == usuario.id_usuario)

        items = query.order_by(Ingreso.id_ingreso.desc()).all()
        return jsonify([_formatear_ingreso(i) for i in items]), 200
    except Exception as exc:
        return jsonify({"error": f"Error al listar ingresos: {str(exc)}"}), 500


def api_crear_ingreso(id_proyecto=None):
    """Registra un nuevo ingreso financiero para un proyecto verificando propiedad y rol."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo debe ser un objeto JSON."}), 400

    proy_id = id_proyecto or data.get("id_proyecto")
    if not proy_id:
        return jsonify({"error": "El identificador del proyecto es obligatorio."}), 400

    proy, error_resp = _comprobar_autorizacion_financiera(id_proyecto=proy_id)
    if error_resp:
        return error_resp

    concepto = data.get("concepto")
    if not concepto or not str(concepto).strip():
        return jsonify({"error": "El concepto del ingreso es obligatorio."}), 400

    monto = data.get("monto")
    try:
        monto_dec = Decimal(str(monto))
        if monto_dec <= 0:
            return jsonify({"error": "El monto debe ser un número positivo."}), 400
    except Exception:
        return jsonify({"error": "El monto debe ser un número decimal válido."}), 400

    try:
        ingreso = Ingreso(
            id_proyecto=int(proy_id),
            concepto=str(concepto).strip()[:255],
            monto=monto_dec,
            estado=True
        )
        db.session.add(ingreso)
        db.session.commit()
        return jsonify(_formatear_ingreso(ingreso)), 201
    except Exception as exc:
        db.session.rollback()
        return jsonify({"error": f"Error al registrar ingreso: {str(exc)}"}), 500
