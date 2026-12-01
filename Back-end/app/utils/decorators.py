import functools
import jwt
from flask import request, jsonify, current_app, g

from app.config.database import db
from app.models.usuario import Usuario


def token_required(f):
    """
    Verifica que la petición incluya un token JWT válido y vigente en el header Authorization.
    Comprueba existencia y estado activo del usuario asociado.
    """
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if current_app.config.get("LOGIN_DISABLED", False):
            return f(*args, **kwargs)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return jsonify({"error": "Token de autenticación faltante."}), 401

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "Formato de token inválido. Debe ser 'Bearer <token>'."}), 401

        token = parts[1]
        try:
            secret = current_app.config.get("SECRET_KEY")
            if not secret:
                return jsonify({"error": "Configuración de seguridad del servidor inválida."}), 500

            payload = jwt.decode(token, secret, algorithms=["HS256"])
            usuario_id = payload.get("id_usuario")
            if not usuario_id:
                return jsonify({"error": "Token inválido: identificador de usuario faltante."}), 401

            # Validación de autorización por defecto: si el token especifica rol, debe ser un rol conocido
            if "rol" in payload:
                rol_claim = str(payload.get("rol") or "").strip().lower()
                roles_validos = {"administrador", "admin", "jefe", "supervisor", "ingeniero", "operador"}
                if not rol_claim or rol_claim not in roles_validos:
                    return jsonify({"error": "Acceso denegado: Rol inválido o desconocido en el token de autenticación."}), 403

            usuario = db.session.get(Usuario, usuario_id)
            if not usuario:
                return jsonify({"error": "Usuario no encontrado en el sistema."}), 401

            if not usuario.estado:
                return jsonify({"error": "Cuenta de usuario inactiva o desactivada."}), 401

            if not usuario.rol:
                return jsonify({"error": "Acceso denegado: Usuario sin rol válido asignado en el sistema."}), 403

            g.current_user = usuario
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "El token ha expirado. Por favor inicia sesión nuevamente."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token inválido o corrupto."}), 401
        except Exception as e:
            return jsonify({"error": f"Error validando token: {str(e)}"}), 401

        return f(*args, **kwargs)

    return decorated


def roles_required(*roles_permitidos):
    """
    Decorador para autorizar el acceso según el rol del usuario autenticado.
    Soporta jerarquía empresarial: 'Jefe' y 'Administrador' tienen acceso total.
    'Supervisor' tiene acceso a la administración de precios y proyectos asignados.
    """
    roles_norm = [str(r).strip().lower() for r in roles_permitidos]

    def decorator(f):
        @functools.wraps(f)
        @token_required
        def decorated(*args, **kwargs):
            if current_app.config.get("LOGIN_DISABLED", False):
                return f(*args, **kwargs)

            usuario = getattr(g, "current_user", None)
            if not usuario or not usuario.rol:
                return jsonify({"error": "Usuario sin rol asignado o no autenticado."}), 403

            rol_usuario = usuario.rol.nombre.strip().lower()

            # 'Administrador' y 'Jefe' gozan de acceso administrativo completo
            if rol_usuario in ("administrador", "jefe", "admin"):
                return f(*args, **kwargs)

            # Verificar si coincide con alguno de los roles permitidos
            # Mapeo de sinónimos: supervisor / ingeniero
            es_permitido = False
            for r in roles_norm:
                if r == rol_usuario:
                    es_permitido = True
                    break
                if r in ("jefe", "administrador") and rol_usuario in ("jefe", "administrador"):
                    es_permitido = True
                    break
                if r in ("supervisor", "ingeniero") and rol_usuario in ("supervisor", "ingeniero"):
                    es_permitido = True
                    break

            if not es_permitido:
                return jsonify({
                    "error": f"Acceso denegado: Se requiere uno de los roles permitidos ({', '.join(roles_permitidos)})."
                }), 403

            return f(*args, **kwargs)

        return decorated

    return decorator


def role_required(rol_permitido):
    """Alias para rol único."""
    return roles_required(rol_permitido)
