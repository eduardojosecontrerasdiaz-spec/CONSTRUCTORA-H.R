from flask import request, jsonify, g
from app.services.auth_service import (
    registrar_usuario,
    autenticar_usuario,
    autenticar_o_registrar_con_google,
    solicitar_recuperacion_contrasena,
    verificar_codigo_recuperacion,
    restablecer_contrasena,
    obtener_roles_activos
)
from app.utils.decorators import token_required


def api_login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Cuerpo de solicitud JSON inválido."}), 400

    correo = data.get("correo") or data.get("username")
    contrasena = data.get("contrasena") or data.get("password")

    try:
        resultado = autenticar_usuario(correo, contrasena)
        try:
            from app.services.auditoria_service import registrar_auditoria
            u = resultado.get("usuario") or {}
            if u.get("id_usuario"):
                registrar_auditoria(
                    id_usuario=u["id_usuario"],
                    accion="LOGIN",
                    entidad="autenticacion",
                    id_entidad=u["id_usuario"],
                    descripcion=f"Inicio de sesión exitoso: {u.get('correo')} ({u.get('rol', 'Usuario')})"
                )
        except Exception:
            pass
        return jsonify(resultado), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 401
    except Exception as e:
        return jsonify({"error": f"Error interno en autenticación: {str(e)}"}), 500


def api_register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Cuerpo de solicitud JSON inválido."}), 400

    # Soporte para campos en inglés o nombres unificados
    if "username" in data and not data.get("nombre"):
        parts = data["username"].strip().split(" ", 1)
        data["nombre"] = parts[0]
        data["apellido"] = parts[1] if len(parts) > 1 else "Usuario"

    if "password" in data and not data.get("contrasena"):
        data["contrasena"] = data["password"]

    if "email" in data and not data.get("correo"):
        data["correo"] = data["email"]

    try:
        # El registro público NUNCA permite asignar roles administrativos
        usuario = registrar_usuario(data, es_registro_publico=True)
        from app.services.auth_service import generar_token
        token = generar_token(usuario)
        return jsonify({
            "token": token,
            "usuario": usuario.to_dict(),
            "mensaje": "Usuario registrado exitosamente."
        }), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": f"Error interno al registrar usuario: {str(e)}"}), 500


@token_required
def api_perfil():
    return jsonify({"usuario": g.current_user.to_dict()}), 200


def api_google_auth():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Cuerpo de solicitud JSON inválido."}), 400

    try:
        resultado = autenticar_o_registrar_con_google(data)
        status_code = 201 if resultado.get("nuevo") else 200
        return jsonify(resultado), status_code
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": f"Error interno en autenticación con Google: {str(e)}"}), 500


def api_listar_roles():
    try:
        roles = obtener_roles_activos()
        return jsonify(roles), 200
    except Exception as e:
        return jsonify({"error": f"Error al consultar roles: {str(e)}"}), 500


# =========================================================================
# RF02 — CONTROLADORES DE RECUPERACIÓN DE CONTRASEÑA
# =========================================================================

def api_solicitar_recuperacion():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Cuerpo de solicitud JSON inválido."}), 400

    correo = data.get("correo") or data.get("email")
    try:
        resultado = solicitar_recuperacion_contrasena(correo)
        # Purga de seguridad: Nunca exponer codigo_dev en la respuesta HTTP pública
        resultado_publico = {
            "mensaje": resultado.get("mensaje"),
            "solicitado": resultado.get("solicitado", True)
        }
        return jsonify(resultado_publico), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno al solicitar recuperación: {str(e)}"}), 500


def api_verificar_codigo():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Cuerpo de solicitud JSON inválido."}), 400

    correo = data.get("correo") or data.get("email")
    codigo = data.get("codigo")
    try:
        resultado = verificar_codigo_recuperacion(correo, codigo)
        return jsonify(resultado), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno al verificar código: {str(e)}"}), 500


def api_restablecer_contrasena():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Cuerpo de solicitud JSON inválido."}), 400

    correo = data.get("correo") or data.get("email")
    codigo = data.get("codigo")
    nueva_contrasena = data.get("nueva_contrasena") or data.get("password") or data.get("contrasena")

    try:
        resultado = restablecer_contrasena(correo, codigo, nueva_contrasena)
        return jsonify(resultado), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno al restablecer contraseña: {str(e)}"}), 500
