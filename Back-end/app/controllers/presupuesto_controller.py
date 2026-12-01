from flask import jsonify, request, g, Response

from app.config.database import db
from app.models.presupuesto import Presupuesto
from app.models.proyecto import Proyecto
from app.services.presupuesto_service import (
    crear_presupuesto,
    obtener_presupuesto_por_id,
    listar_presupuestos_por_proyecto,
    agregar_detalle_presupuesto,
    actualizar_detalle_presupuesto,
    eliminar_detalle_presupuesto,
    actualizar_estado_presupuesto,
    crear_version_presupuesto,
    listar_versiones_por_presupuesto,
    obtener_pdf_presupuesto,
)

from app.services.calculo_service import (
    calcular_materiales_por_area,
    guardar_presupuesto_calculado,
)

from app.services.proyecto_service import (
    _es_admin,
    _es_supervisor_o_ingeniero,
)

from app.schemas.presupuesto_schema import (
    PresupuestoSchema,
    DetallePresupuestoSchema,
    VersionPresupuestoSchema,
)


presupuesto_schema = PresupuestoSchema()
presupuestos_schema = PresupuestoSchema(many=True)
detalle_schema = DetallePresupuestoSchema()
version_schema = VersionPresupuestoSchema()
versiones_schema = VersionPresupuestoSchema(many=True)


def _respuesta_error_value(exc):
    mensaje = str(exc)
    if "no existe" in mensaje.lower():
        return jsonify({"error": mensaje}), 404
    return jsonify({"error": mensaje}), 400


def _comprobar_permiso_presupuesto(presupuesto=None, id_proyecto=None, solo_admin=False):
    """
    Verifica que el usuario actual tenga autorización sobre el presupuesto o proyecto.
    - Administrador / Jefe: Acceso total.
    - Supervisor / Ingeniero: Solo proyectos asignados a su id_usuario.
    - Operador u otros roles: Solo proyectos asignados si es lectura, bloqueado en mutaciones.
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

    if solo_admin:
        raise PermissionError("Esta operación requiere rol Administrador o Jefe.")

    proy = None
    if presupuesto and presupuesto.proyecto:
        proy = presupuesto.proyecto
    elif id_proyecto:
        proy = db.session.get(Proyecto, id_proyecto)

    if not proy:
        # Si el proyecto no existe en la base de datos, no permitir operación
        return

    if _es_supervisor_o_ingeniero(usuario):
        if proy.id_usuario != usuario.id_usuario:
            raise PermissionError("No tiene autorización para operar presupuestos de otros usuarios.")
    elif usuario.rol and usuario.rol.nombre.strip().lower() == "operador":
        if proy.id_usuario != usuario.id_usuario:
            raise PermissionError("No tiene autorización para consultar o modificar presupuestos de otros usuarios.")
    else:
        raise PermissionError("Acceso no autorizado para su rol.")


def api_crear_presupuesto(id_proyecto):
    """Crea un presupuesto asociado a un proyecto comprobando propiedad."""
    from flask import current_app
    if not current_app.config.get("LOGIN_DISABLED", False):
        try:
            _comprobar_permiso_presupuesto(id_proyecto=id_proyecto)
        except PermissionError as exc:
            return jsonify({"error": str(exc)}), 403

    json_data = request.get_json(silent=True)
    if not isinstance(json_data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    data = dict(json_data)
    data["id_proyecto"] = id_proyecto

    try:
        presupuesto = crear_presupuesto(data)
        return jsonify(presupuesto_schema.dump(presupuesto)), 201
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError:
        return jsonify({"error": "Error interno al procesar la solicitud en el servidor."}), 500


def api_listar_todos_presupuestos():
    """Lista todos los presupuestos respetando el aislamiento de proyectos por usuario."""
    from flask import current_app
    usuario = getattr(g, "current_user", None)

    if not current_app.config.get("LOGIN_DISABLED", False):
        if not usuario or not usuario.rol:
            return jsonify({"error": "Acceso denegado: Usuario no autenticado o sin rol asignado."}), 403

    try:
        query = Presupuesto.query
        if usuario and usuario.rol:
            if not _es_admin(usuario):
                # Supervisor, Ingeniero y Operador solo ven presupuestos de sus proyectos asignados
                query = query.join(Proyecto).filter(Proyecto.id_usuario == usuario.id_usuario)

        presupuestos = query.order_by(Presupuesto.id_presupuesto.desc()).all()
        return jsonify(presupuestos_schema.dump(presupuestos)), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


def api_listar_presupuestos(id_proyecto):
    """Lista los presupuestos asociados a un proyecto específico."""
    try:
        _comprobar_permiso_presupuesto(id_proyecto=id_proyecto)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    try:
        presupuestos = listar_presupuestos_por_proyecto(id_proyecto)
        return jsonify(presupuestos_schema.dump(presupuestos)), 200
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError:
        return jsonify({"error": "Error interno al listar los presupuestos del proyecto."}), 500


def api_obtener_presupuesto(id_presupuesto):
    """Consulta un presupuesto por su identificador verificando autorización."""
    try:
        presupuesto = obtener_presupuesto_por_id(id_presupuesto)
        if presupuesto is None:
            return jsonify({"error": "El presupuesto indicado no existe."}), 404

        _comprobar_permiso_presupuesto(presupuesto=presupuesto)
        return jsonify(presupuesto_schema.dump(presupuesto)), 200
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError:
        return jsonify({"error": "Error interno al procesar la solicitud en el servidor."}), 500


def api_agregar_detalle(id_presupuesto):
    """Agrega un material al presupuesto."""
    from flask import current_app
    if not current_app.config.get("LOGIN_DISABLED", False):
        try:
            presupuesto = obtener_presupuesto_por_id(id_presupuesto)
            if presupuesto is None:
                return jsonify({"error": "El presupuesto indicado no existe."}), 404

            _comprobar_permiso_presupuesto(presupuesto=presupuesto)
        except PermissionError as exc:
            return jsonify({"error": str(exc)}), 403

    json_data = request.get_json(silent=True)
    if not isinstance(json_data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        detalle = agregar_detalle_presupuesto(id_presupuesto, json_data)
        return jsonify(detalle_schema.dump(detalle)), 201
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError:
        return jsonify({"error": "Error interno al procesar la solicitud en el servidor."}), 500


def api_actualizar_detalle(id_presupuesto, id_detalle):
    """Actualiza cantidad o precio unitario de un detalle existente."""
    from flask import current_app
    if not current_app.config.get("LOGIN_DISABLED", False):
        try:
            presupuesto = obtener_presupuesto_por_id(id_presupuesto)
            if presupuesto is None:
                return jsonify({"error": "El presupuesto indicado no existe."}), 404

            _comprobar_permiso_presupuesto(presupuesto=presupuesto)
        except PermissionError as exc:
            return jsonify({"error": str(exc)}), 403

    json_data = request.get_json(silent=True)
    if not isinstance(json_data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        detalle = actualizar_detalle_presupuesto(id_presupuesto, id_detalle, json_data)
        return jsonify(detalle_schema.dump(detalle)), 200
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


def api_eliminar_detalle(id_presupuesto, id_detalle):
    """Elimina un detalle del presupuesto y recalcula su total."""
    from flask import current_app
    if not current_app.config.get("LOGIN_DISABLED", False):
        try:
            presupuesto = obtener_presupuesto_por_id(id_presupuesto)
            if presupuesto is None:
                return jsonify({"error": "El presupuesto indicado no existe."}), 404

            _comprobar_permiso_presupuesto(presupuesto=presupuesto)
        except PermissionError as exc:
            return jsonify({"error": str(exc)}), 403

    try:
        eliminar_detalle_presupuesto(id_presupuesto, id_detalle)
        return jsonify({"mensaje": f"Detalle {id_detalle} eliminado exitosamente del presupuesto {id_presupuesto}."}), 200
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


def api_actualizar_estado_presupuesto(id_presupuesto):
    """Actualiza el estado de un presupuesto (aprobado, rechazado, etc.). Requiere Jefe/Admin."""
    json_data = request.get_json(silent=True) or {}
    if not isinstance(json_data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    nuevo_estado = json_data.get("estado")
    motivo_rechazo = json_data.get("motivo_rechazo")
    if not nuevo_estado:
        return jsonify({"error": "El campo 'estado' es obligatorio."}), 400

    try:
        presupuesto = actualizar_estado_presupuesto(id_presupuesto, nuevo_estado, motivo_rechazo)
        return jsonify(presupuesto_schema.dump(presupuesto)), 200
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


def api_crear_version_presupuesto(id_presupuesto):
    """Genera una instantánea histórica (versión) del presupuesto."""
    try:
        presupuesto = obtener_presupuesto_por_id(id_presupuesto)
        if presupuesto is None:
            return jsonify({"error": "El presupuesto indicado no existe."}), 404

        _comprobar_permiso_presupuesto(presupuesto=presupuesto)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    json_data = request.get_json(silent=True) or {}
    motivo = json_data.get("motivo")

    try:
        version = crear_version_presupuesto(id_presupuesto, motivo=motivo)
        return jsonify(version_schema.dump(version)), 201
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


def api_listar_versiones_presupuesto(id_presupuesto):
    """Lista el historial de versiones de un presupuesto."""
    try:
        presupuesto = obtener_presupuesto_por_id(id_presupuesto)
        if presupuesto is None:
            return jsonify({"error": "El presupuesto indicado no existe."}), 404

        _comprobar_permiso_presupuesto(presupuesto=presupuesto)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    try:
        versiones = listar_versiones_por_presupuesto(id_presupuesto)
        return jsonify(versiones_schema.dump(versiones)), 200
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


def api_descargar_pdf_presupuesto(id_presupuesto):
    """Descarga el presupuesto en formato PDF formal nativo."""
    try:
        presupuesto = obtener_presupuesto_por_id(id_presupuesto)
        if presupuesto is None:
            return jsonify({"error": "El presupuesto indicado no existe."}), 404

        _comprobar_permiso_presupuesto(presupuesto=presupuesto)

        pdf_bytes = obtener_pdf_presupuesto(id_presupuesto)
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": f"inline; filename=presupuesto_{id_presupuesto}.pdf"}
        )
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return _respuesta_error_value(exc)
    except Exception as exc:
        return jsonify({"error": f"Error al generar PDF: {str(exc)}"}), 500


def api_calcular_materiales(id_proyecto=None):
    """Calcula materiales sugeridos y costo estimado a partir del área en m² y una plantilla base o tipo de obra."""
    if id_proyecto:
        try:
            _comprobar_permiso_presupuesto(id_proyecto=id_proyecto)
        except PermissionError as exc:
            return jsonify({"error": str(exc)}), 403

    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un objeto JSON."}), 400

    area_m2 = data.get("area_m2")
    if (area_m2 is None or str(area_m2).strip() == "") and id_proyecto:
        proy = db.session.get(Proyecto, id_proyecto)
        if proy and proy.area_m2:
            area_m2 = proy.area_m2

    if area_m2 is None or str(area_m2).strip() == "":
        return jsonify({"error": "Debe especificar el área de trabajo en m² (area_m2)."}), 400

    id_plantilla = data.get("id_plantilla") or data.get("plantilla_id")
    tipo_obra = data.get("tipo_obra")
    nivel_acabado = data.get("nivel_acabado", "completo")
    categoria = data.get("categoria")

    if not id_plantilla and not tipo_obra:
        return jsonify({"error": "Debe seleccionar una plantilla base (id_plantilla) o un tipo de obra (tipo_obra)."}), 400

    desperdicio_pct = data.get("desperdicio_pct")
    if desperdicio_pct is None:
        desperdicio_pct = data.get("porcentaje_desperdicio", 5.0)

    try:
        resultado = calcular_materiales_por_area(
            area_m2=area_m2,
            id_plantilla=id_plantilla,
            desperdicio_pct=desperdicio_pct,
            tipo_obra=tipo_obra,
            nivel_acabado=nivel_acabado,
            categoria=categoria
        )
        return jsonify(resultado), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Error interno en el cálculo: {str(exc)}"}), 500


def api_guardar_presupuesto_calculado(id_proyecto=None):
    """Crea un presupuesto con su lista de materiales calculados de forma atómica."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un objeto JSON."}), 400

    proy_id = id_proyecto or data.get("id_proyecto")
    if not proy_id:
        return jsonify({"error": "El identificador del proyecto (id_proyecto) es obligatorio."}), 400

    try:
        _comprobar_permiso_presupuesto(id_proyecto=proy_id)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    categoria = data.get("categoria", "Presupuesto Calculado por m²")
    items = data.get("items") or data.get("materiales") or []
    estado = data.get("estado", "borrador")

    try:
        presupuesto = guardar_presupuesto_calculado(
            id_proyecto=proy_id,
            categoria=categoria,
            items_materiales=items,
            estado=estado
        )
        return jsonify(presupuesto_schema.dump(presupuesto)), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Error al guardar presupuesto calculado: {str(exc)}"}), 500
