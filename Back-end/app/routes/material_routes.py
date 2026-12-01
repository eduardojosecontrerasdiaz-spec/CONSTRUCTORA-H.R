from flask import Blueprint
from app.controllers.material_controller import (
    api_listar_materiales,
    api_obtener_material,
    api_crear_material,
    api_actualizar_material,
    api_eliminar_material,
    api_crear_material_desde_tienda
)
from app.utils.decorators import token_required, roles_required

material_bp = Blueprint("material", __name__)


@material_bp.route("/materiales", methods=["GET"])
@token_required
def listar_materiales_route():
    return api_listar_materiales()


@material_bp.route("/materiales/<int:id_material>", methods=["GET"])
@token_required
def obtener_material_route(id_material):
    return api_obtener_material(id_material)


@material_bp.route("/materiales", methods=["POST"])
@roles_required("Administrador", "Jefe")
def crear_material_route():
    return api_crear_material()


@material_bp.route("/materiales/<int:id_material>", methods=["PUT", "PATCH"])
@roles_required("Administrador", "Jefe")
def actualizar_material_route(id_material):
    return api_actualizar_material(id_material)


@material_bp.route("/materiales/<int:id_material>", methods=["DELETE"])
@roles_required("Administrador", "Jefe")
def eliminar_material_route(id_material):
    return api_eliminar_material(id_material)


@material_bp.route("/insumos/desde-tienda", methods=["POST"])
@material_bp.route("/insumos", methods=["POST"])
@token_required
def crear_material_desde_tienda_route():
    return api_crear_material_desde_tienda()

