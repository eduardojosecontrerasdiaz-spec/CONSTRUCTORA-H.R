from flask import Blueprint
from app.controllers.precio_controller import (
    api_resumen_precios,
    api_historial_material,
    api_actualizar_precios,
    api_buscar_precios_vivo
)
from app.utils.decorators import token_required, roles_required

precio_bp = Blueprint("precio", __name__)


@precio_bp.route("/precios/resumen", methods=["GET"])
@token_required
def resumen_precios_route():
    return api_resumen_precios()


@precio_bp.route("/precios/buscar-vivo", methods=["GET"])
@token_required
def buscar_precios_vivo_route():
    return api_buscar_precios_vivo()


@precio_bp.route("/precios/materiales/<int:id_material>/historial", methods=["GET"])
@token_required
def historial_material_route(id_material):
    return api_historial_material(id_material)


@precio_bp.route("/precios/actualizar", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def actualizar_precios_route():
    return api_actualizar_precios()
