from flask import Blueprint
from app.controllers.ingreso_controller import (
    api_listar_ingresos,
    api_crear_ingreso,
)
from app.utils.decorators import roles_required

ingreso_bp = Blueprint("ingreso", __name__)


@ingreso_bp.route("/ingresos", methods=["GET"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def listar_todos_ingresos():
    return api_listar_ingresos()


@ingreso_bp.route("/ingresos", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_ingreso_global():
    return api_crear_ingreso()


@ingreso_bp.route("/proyectos/<int:id_proyecto>/ingresos", methods=["GET"])
@ingreso_bp.route("/ingresos/proyecto/<int:id_proyecto>", methods=["GET"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def listar_ingresos_proyecto(id_proyecto):
    return api_listar_ingresos(id_proyecto)


@ingreso_bp.route("/proyectos/<int:id_proyecto>/ingresos", methods=["POST"])
@ingreso_bp.route("/ingresos/proyecto/<int:id_proyecto>", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_ingreso_proyecto(id_proyecto):
    return api_crear_ingreso(id_proyecto)
