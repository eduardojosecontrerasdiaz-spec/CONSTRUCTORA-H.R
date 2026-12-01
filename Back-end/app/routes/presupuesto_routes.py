from flask import Blueprint

from app.controllers.presupuesto_controller import (
    api_crear_presupuesto,
    api_obtener_presupuesto,
    api_listar_presupuestos,
    api_agregar_detalle,
    api_actualizar_detalle,
    api_eliminar_detalle,
    api_actualizar_estado_presupuesto,
    api_listar_todos_presupuestos,
    api_crear_version_presupuesto,
    api_listar_versiones_presupuesto,
    api_calcular_materiales,
    api_guardar_presupuesto_calculado,
    api_descargar_pdf_presupuesto,
)
from app.utils.decorators import token_required, roles_required

presupuesto_bp = Blueprint("presupuesto", __name__)


# Listar todos los presupuestos (filtrado por usuario si es Supervisor/Ingeniero)
@presupuesto_bp.route("/presupuestos", methods=["GET"])
@token_required
def listar_todos_presupuestos_route():
    return api_listar_todos_presupuestos()


# Crear un presupuesto para un proyecto
@presupuesto_bp.route("/proyectos/<int:id_proyecto>/presupuestos", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_presupuesto_route(id_proyecto):
    return api_crear_presupuesto(id_proyecto)


# Listar los presupuestos de un proyecto
@presupuesto_bp.route("/proyectos/<int:id_proyecto>/presupuestos", methods=["GET"])
@token_required
def listar_presupuestos_route(id_proyecto):
    return api_listar_presupuestos(id_proyecto)


# Consultar un presupuesto específico
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>", methods=["GET"])
@token_required
def obtener_presupuesto_route(id_presupuesto):
    return api_obtener_presupuesto(id_presupuesto)


# Descargar presupuesto en formato PDF formal (RF18)
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/pdf", methods=["GET"])
@token_required
def descargar_pdf_presupuesto_route(id_presupuesto):
    return api_descargar_pdf_presupuesto(id_presupuesto)


# Actualizar estado de aprobación/rechazo (Jefe / Administrador exclusivamente)
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/estado", methods=["PATCH", "PUT"])
@roles_required("Administrador", "Jefe")
def actualizar_estado_presupuesto_route(id_presupuesto):
    return api_actualizar_estado_presupuesto(id_presupuesto)


# Agregar un detalle a un presupuesto
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/detalles", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def agregar_detalle_route(id_presupuesto):
    return api_agregar_detalle(id_presupuesto)


# Actualizar un detalle del presupuesto
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/detalles/<int:id_detalle>", methods=["PUT", "PATCH"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def actualizar_detalle_route(id_presupuesto, id_detalle):
    return api_actualizar_detalle(id_presupuesto, id_detalle)


# Eliminar un detalle del presupuesto
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/detalles/<int:id_detalle>", methods=["DELETE"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def eliminar_detalle_route(id_presupuesto, id_detalle):
    return api_eliminar_detalle(id_presupuesto, id_detalle)


# Crear una nueva versión (instantánea) de un presupuesto
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/versiones", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_version_presupuesto_route(id_presupuesto):
    return api_crear_version_presupuesto(id_presupuesto)


# Listar versiones históricas de un presupuesto
@presupuesto_bp.route("/presupuestos/<int:id_presupuesto>/versiones", methods=["GET"])
@token_required
def listar_versiones_presupuesto_route(id_presupuesto):
    return api_listar_versiones_presupuesto(id_presupuesto)


# Calcular materiales basados en m² y plantilla
@presupuesto_bp.route("/presupuestos/calcular-materiales", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def calcular_materiales_route():
    return api_calcular_materiales()


@presupuesto_bp.route("/proyectos/<int:id_proyecto>/calcular-materiales", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def calcular_materiales_proyecto_route(id_proyecto):
    return api_calcular_materiales(id_proyecto)


# Guardar presupuesto con desglose calculado
@presupuesto_bp.route("/presupuestos/crear-con-detalles", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_presupuesto_con_detalles_route():
    return api_guardar_presupuesto_calculado()


@presupuesto_bp.route("/proyectos/<int:id_proyecto>/presupuestos-calculados", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_presupuesto_calculado_proyecto_route(id_proyecto):
    return api_guardar_presupuesto_calculado(id_proyecto)
