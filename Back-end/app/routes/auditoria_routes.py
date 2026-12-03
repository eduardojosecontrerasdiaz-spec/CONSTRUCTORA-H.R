from flask import Blueprint
from app.controllers.auditoria_controller import (
    api_listar_auditorias,
    api_obtener_auditoria,
)
from app.utils.decorators import roles_required

auditoria_bp = Blueprint("auditoria", __name__)

auditoria_bp.route("/auditoria", methods=["GET"])(roles_required("Administrador", "Jefe")(api_listar_auditorias))
auditoria_bp.route("/auditoria/<int:id_auditoria>", methods=["GET"])(roles_required("Administrador", "Jefe")(api_obtener_auditoria))
