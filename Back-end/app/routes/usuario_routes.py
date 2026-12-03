from flask import Blueprint
from app.controllers.usuario_controller import (
    api_listar_usuarios,
    api_obtener_usuario,
    api_crear_usuario,
    api_actualizar_usuario,
    api_cambiar_estado_usuario,
)
from app.utils.decorators import roles_required

usuario_bp = Blueprint("usuario", __name__)

# Gestión de usuarios del sistema: estrictamente para Administrador y Jefe
usuario_bp.route("/usuarios", methods=["GET"])(roles_required("Administrador", "Jefe")(api_listar_usuarios))
usuario_bp.route("/usuarios", methods=["POST"])(roles_required("Administrador", "Jefe")(api_crear_usuario))
usuario_bp.route("/usuarios/<int:id_usuario>", methods=["GET"])(roles_required("Administrador", "Jefe")(api_obtener_usuario))
usuario_bp.route("/usuarios/<int:id_usuario>", methods=["PUT", "PATCH"])(roles_required("Administrador", "Jefe")(api_actualizar_usuario))
usuario_bp.route("/usuarios/<int:id_usuario>/estado", methods=["PATCH"])(roles_required("Administrador", "Jefe")(api_cambiar_estado_usuario))
