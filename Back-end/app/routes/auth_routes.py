from flask import Blueprint
from app import limiter
from app.controllers.auth_controller import (
    api_login,
    api_register,
    api_perfil,
    api_google_auth,
    api_listar_roles,
    api_solicitar_recuperacion,
    api_verificar_codigo,
    api_restablecer_contrasena
)

auth_bp = Blueprint("auth", __name__)

# Endpoints con límite de tasa (Rate Limiting: 10 peticiones por minuto)
auth_bp.route("/login", methods=["POST"])(limiter.limit("10 per minute")(api_login))
auth_bp.route("/register", methods=["POST"])(api_register)
auth_bp.route("/google", methods=["POST"])(api_google_auth)
auth_bp.route("/google-login", methods=["POST"])(api_google_auth)
auth_bp.route("/roles", methods=["GET"])(api_listar_roles)
auth_bp.route("/perfil", methods=["GET"])(api_perfil)
auth_bp.route("/me", methods=["GET"])(api_perfil)

# RF02 — Recuperación de contraseña (protegido contra fuerza bruta con límite de 10 peticiones por minuto)
auth_bp.route("/recuperar-contrasena", methods=["POST"])(limiter.limit("10 per minute")(api_solicitar_recuperacion))
auth_bp.route("/verificar-codigo", methods=["POST"])(limiter.limit("10 per minute")(api_verificar_codigo))
auth_bp.route("/restablecer-contrasena", methods=["POST"])(limiter.limit("10 per minute")(api_restablecer_contrasena))
