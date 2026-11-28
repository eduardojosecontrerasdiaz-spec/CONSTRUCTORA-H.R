from flask import Blueprint
from app.controllers.cliente_controller import (
    api_listar_clientes,
    api_obtener_cliente,
    api_crear_cliente,
    api_actualizar_cliente,
    api_desactivar_cliente,
    api_activar_cliente,
    api_eliminar_cliente,
)
from app.utils.decorators import token_required, roles_required

cliente_bp = Blueprint("cliente", __name__)


@cliente_bp.route("/clientes", methods=["GET"])
@token_required
def listar_clientes_route():
    return api_listar_clientes()


@cliente_bp.route("/clientes/<int:id_cliente>", methods=["GET"])
@token_required
def obtener_cliente_route(id_cliente):
    return api_obtener_cliente(id_cliente)


@cliente_bp.route("/clientes", methods=["POST"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def crear_cliente_route():
    return api_crear_cliente()


@cliente_bp.route("/clientes/<int:id_cliente>", methods=["PUT", "PATCH"])
@roles_required("Administrador", "Jefe", "Supervisor", "Ingeniero")
def actualizar_cliente_route(id_cliente):
    return api_actualizar_cliente(id_cliente)


@cliente_bp.route("/clientes/<int:id_cliente>/desactivar", methods=["PATCH", "POST"])
@roles_required("Administrador", "Jefe")
def desactivar_cliente_route(id_cliente):
    return api_desactivar_cliente(id_cliente)


@cliente_bp.route("/clientes/<int:id_cliente>/activar", methods=["PATCH", "POST"])
@roles_required("Administrador", "Jefe")
def activar_cliente_route(id_cliente):
    return api_activar_cliente(id_cliente)


@cliente_bp.route("/clientes/<int:id_cliente>", methods=["DELETE"])
@roles_required("Administrador", "Jefe")
def eliminar_cliente_route(id_cliente):
    return api_eliminar_cliente(id_cliente)
