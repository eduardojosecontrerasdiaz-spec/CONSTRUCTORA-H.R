from flask import request, jsonify
from marshmallow import ValidationError
from app.services.material_service import (
    listar_materiales,
    obtener_material_por_id,
    crear_material,
    actualizar_material,
    eliminar_material
)
from app.schemas.material_schema import MaterialSchema

material_schema = MaterialSchema()
materiales_schema = MaterialSchema(many=True)


def api_listar_materiales():
    buscar = request.args.get("buscar")
    try:
        materiales = listar_materiales(buscar=buscar)
        return jsonify([m.to_dict() for m in materiales]), 200
    except Exception as e:
        return jsonify({"error": f"Error al listar materiales: {str(e)}"}), 500


def api_obtener_material(id_material):
    try:
        material = obtener_material_por_id(id_material)
        return jsonify(material.to_dict()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Error al obtener material: {str(e)}"}), 500


def api_crear_material():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        validated_data = material_schema.load(data)
    except ValidationError as err:
        return jsonify({"error": "Error de validación", "detalles": err.messages}), 422

    try:
        material = crear_material(validated_data)
        return jsonify(material.to_dict()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno al crear material: {str(e)}"}), 500


def api_actualizar_material(id_material):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        validated_data = material_schema.load(data, partial=True)
    except ValidationError as err:
        return jsonify({"error": "Error de validación", "detalles": err.messages}), 422

    try:
        material = actualizar_material(id_material, validated_data)
        return jsonify(material.to_dict()), 200
    except ValueError as e:
        codigo = 404 if "no existe" in str(e).lower() else 400
        return jsonify({"error": str(e)}), codigo
    except Exception as e:
        return jsonify({"error": f"Error interno al actualizar material: {str(e)}"}), 500


def api_eliminar_material(id_material):
    try:
        eliminar_material(id_material)
        return jsonify({"mensaje": f"Material {id_material} desactivado correctamente."}), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Error interno al eliminar material: {str(e)}"}), 500


def api_crear_material_desde_tienda():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "El cuerpo de la solicitud debe ser un JSON válido."}), 400

    try:
        from app.services.material_service import guardar_material_desde_tienda
        material = guardar_material_desde_tienda(data)
        return jsonify(material.to_dict()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error al guardar material desde tienda: {str(e)}"}), 500
