from flask import Blueprint
from app.controllers.plantilla_controller import (
    api_listar_plantillas,
    api_obtener_plantilla,
    api_crear_plantilla,
    api_actualizar_plantilla,
    api_cambiar_estado_plantilla,
    api_agregar_detalle_plantilla,
    api_eliminar_detalle_plantilla,
)
from app.utils.decorators import token_required, roles_required

plantilla_bp = Blueprint("plantilla", __name__)

# Consulta de plantillas (abierta a usuarios autenticados: Admin, Supervisor, Ingeniero, etc.)
plantilla_bp.route("/plantillas", methods=["GET"])(token_required(api_listar_plantillas))
plantilla_bp.route("/plantillas/<int:id_plantilla>", methods=["GET"])(token_required(api_obtener_plantilla))

# Modificación y administración de plantillas (RF10: Administrador, Jefe, Ingeniero)
plantilla_bp.route("/plantillas", methods=["POST"])(roles_required("Administrador", "Jefe", "Ingeniero")(api_crear_plantilla))
plantilla_bp.route("/plantillas/<int:id_plantilla>", methods=["PUT", "PATCH"])(roles_required("Administrador", "Jefe", "Ingeniero")(api_actualizar_plantilla))
plantilla_bp.route("/plantillas/<int:id_plantilla>/estado", methods=["PATCH"])(roles_required("Administrador", "Jefe", "Ingeniero")(api_cambiar_estado_plantilla))

# Partidas de la plantilla
plantilla_bp.route("/plantillas/<int:id_plantilla>/detalles", methods=["POST"])(roles_required("Administrador", "Jefe", "Ingeniero")(api_agregar_detalle_plantilla))
plantilla_bp.route("/plantillas/<int:id_plantilla>/detalles/<int:id_detalle>", methods=["DELETE"])(roles_required("Administrador", "Jefe", "Ingeniero")(api_eliminar_detalle_plantilla))
