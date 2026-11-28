from flask import Blueprint
from app.controllers.proyecto_controller import (
    api_listar_proyectos,
    api_obtener_proyecto,
    api_crear_proyecto,
    api_actualizar_proyecto,
    api_desactivar_proyecto,
    api_eliminar_proyecto
)
from app.controllers.presupuesto_controller import api_calcular_materiales
from app.utils.decorators import token_required, roles_required

proyecto_bp = Blueprint("proyecto", __name__)


@proyecto_bp.route("/proyectos", methods=["GET"])
@token_required
def listar_proyectos_route():
    return api_listar_proyectos()


@proyecto_bp.route("/proyectos/<int:id_proyecto>", methods=["GET"])
@token_required
def obtener_proyecto_route(id_proyecto):
    return api_obtener_proyecto(id_proyecto)


@proyecto_bp.route("/proyectos", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_proyecto_route():
    return api_crear_proyecto()


@proyecto_bp.route("/proyectos/<int:id_proyecto>", methods=["PUT", "PATCH"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def actualizar_proyecto_route(id_proyecto):
    return api_actualizar_proyecto(id_proyecto)


@proyecto_bp.route("/proyectos/<int:id_proyecto>/desactivar", methods=["PATCH", "POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def desactivar_proyecto_route(id_proyecto):
    return api_desactivar_proyecto(id_proyecto)


@proyecto_bp.route("/proyectos/<int:id_proyecto>", methods=["DELETE"])
@roles_required("Administrador", "Jefe")
def eliminar_proyecto_route(id_proyecto):
    return api_eliminar_proyecto(id_proyecto)


@proyecto_bp.route("/proyectos/calcular-materiales", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def calcular_materiales_proyectos_route():
    return api_calcular_materiales()


@proyecto_bp.route("/proyectos/<int:id_proyecto>/calcular-materiales", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def calcular_materiales_proyecto_especifico_route(id_proyecto):
    return api_calcular_materiales(id_proyecto=id_proyecto)
