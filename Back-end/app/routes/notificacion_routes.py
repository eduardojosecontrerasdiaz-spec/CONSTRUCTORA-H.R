from flask import Blueprint
from app.controllers.notificacion_controller import (
    api_listar_notificaciones,
    api_obtener_notificacion,
    api_marcar_leida,
    api_marcar_todas_leidas,
    api_contar_no_leidas,
)
from app.utils.decorators import token_required

notificacion_bp = Blueprint("notificacion", __name__)

notificacion_bp.route("/notificaciones", methods=["GET"])(token_required(api_listar_notificaciones))
notificacion_bp.route("/notificaciones/no-leidas/conteo", methods=["GET"])(token_required(api_contar_no_leidas))
notificacion_bp.route("/notificaciones/marcar-todas", methods=["PATCH", "POST"])(token_required(api_marcar_todas_leidas))
notificacion_bp.route("/notificaciones/<int:id_notificacion>", methods=["GET"])(token_required(api_obtener_notificacion))
notificacion_bp.route("/notificaciones/<int:id_notificacion>/leer", methods=["PATCH", "POST"])(token_required(api_marcar_leida))
