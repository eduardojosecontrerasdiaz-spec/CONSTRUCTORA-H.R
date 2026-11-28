from flask import jsonify, request, g
from marshmallow import ValidationError
from app.services.cliente_service import (
    listar_clientes,
    obtener_cliente_por_id,
    crear_cliente,
    actualizar_cliente,
    desactivar_cliente,
    activar_cliente,
    eliminar_cliente,
)
from app.schemas.cliente_schema import ClienteSchema

cliente_schema = ClienteSchema()
clientes_schema = ClienteSchema(many=True)


def _formatear_error_valor(exc):
    mensaje = str(exc)
    if "no existe" in mensaje.lower():
        return jsonify({"error": mensaje}), 404
    return jsonify({"error": mensaje}), 400


def api_listar_clientes():
    """Lista clientes con soporte para filtrado por estado y término de búsqueda."""
    estado = request.args.get("estado")
    buscar = request.args.get("buscar")
    try:
        clientes = listar_clientes(estado=estado, buscar=buscar)
        return jsonify([c.to_dict() for c in clientes]), 200
    except Exception as e:
        return jsonify({"error": f"Error al listar clientes: {str(e)}"}), 500


def api_obtener_cliente(id_cliente):
    """Obtiene un cliente por su identificador único."""
    try:
        cliente = obtener_cliente_por_id(id_cliente)
        return jsonify(cliente.to_dict()), 200
    except ValueError as e:
        return _formatear_error_valor(e)
    except Exception as e:
        return jsonify({"error": f"Error al consultar cliente: {str(e)}"}), 500


def api_crear_cliente():
    """Registra un nuevo cliente validando todos los campos requeridos con Marshmallow."""
    json_data = request.get_json(silent=True)
    if not isinstance(json_data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        validated_data = cliente_schema.load(json_data)
    except ValidationError as err:
        return jsonify({"error": "Error de validación", "detalles": err.messages}), 422

    data = dict(validated_data)
    if hasattr(g, "current_user") and g.current_user and not data.get("id_usuario"):
        data["id_usuario"] = g.current_user.id_usuario

    try:
        cliente = crear_cliente(data)
        return jsonify(cliente.to_dict()), 201
    except ValueError as e:
        return _formatear_error_valor(e)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Error inesperado al crear cliente: {str(e)}"}), 500


def api_actualizar_cliente(id_cliente):
    """Actualiza datos del cliente aplicando validación parcial de esquema."""
    json_data = request.get_json(silent=True)
    if not isinstance(json_data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        validated_data = cliente_schema.load(json_data, partial=True)
    except ValidationError as err:
        return jsonify({"error": "Error de validación", "detalles": err.messages}), 422

    try:
        cliente = actualizar_cliente(id_cliente, validated_data)
        return jsonify(cliente.to_dict()), 200
    except ValueError as e:
        return _formatear_error_valor(e)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Error inesperado al actualizar cliente: {str(e)}"}), 500


def api_desactivar_cliente(id_cliente):
    """Desactiva lógicamente un cliente."""
    try:
        cliente = desactivar_cliente(id_cliente)
        return jsonify({
            "mensaje": f"Cliente '{cliente.nombre}' desactivado exitosamente.",
            "cliente": cliente.to_dict()
        }), 200
    except ValueError as e:
        return _formatear_error_valor(e)
    except Exception as e:
        return jsonify({"error": f"Error al desactivar cliente: {str(e)}"}), 500


def api_activar_cliente(id_cliente):
    """Reactiva un cliente inactivo."""
    try:
        cliente = activar_cliente(id_cliente)
        return jsonify({
            "mensaje": f"Cliente '{cliente.nombre}' reactivado exitosamente.",
            "cliente": cliente.to_dict()
        }), 200
    except ValueError as e:
        return _formatear_error_valor(e)
    except Exception as e:
        return jsonify({"error": f"Error al activar cliente: {str(e)}"}), 500


def api_eliminar_cliente(id_cliente):
    """Eliminación física con control de integridad referencial."""
    try:
        eliminar_cliente(id_cliente)
        return jsonify({"mensaje": f"Cliente {id_cliente} eliminado correctamente."}), 200
    except ValueError as e:
        return _formatear_error_valor(e)
    except Exception as e:
        return jsonify({"error": f"Error al eliminar cliente: {str(e)}"}), 500
