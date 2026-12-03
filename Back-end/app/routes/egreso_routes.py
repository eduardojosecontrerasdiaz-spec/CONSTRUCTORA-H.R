from flask import Blueprint
from app.controllers.egreso_controller import (
    api_listar_egresos,
    api_crear_egreso,
)
from app.utils.decorators import roles_required

egreso_bp = Blueprint("egreso", __name__)


@egreso_bp.route("/egresos", methods=["GET"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def listar_todos_egresos():
    return api_listar_egresos()


@egreso_bp.route("/egresos", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_egreso_global():
    return api_crear_egreso()


@egreso_bp.route("/proyectos/<int:id_proyecto>/egresos", methods=["GET"])
@egreso_bp.route("/egresos/proyecto/<int:id_proyecto>", methods=["GET"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def listar_egresos_proyecto(id_proyecto):
    return api_listar_egresos(id_proyecto)


@egreso_bp.route("/proyectos/<int:id_proyecto>/egresos", methods=["POST"])
@egreso_bp.route("/egresos/proyecto/<int:id_proyecto>", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_egreso_proyecto(id_proyecto):
    return api_crear_egreso(id_proyecto)
