from flask import jsonify, request
from app.models.material import Material
from app.models.material_proveedor import MaterialProveedor
from app.models.historial_precio_material import HistorialPrecioMaterial
from app.services.precio_service import actualizar_precios_proveedor


def api_resumen_precios():
    try:
        asociaciones = MaterialProveedor.query.filter_by(activo=True).all()
        resultado = []
        for a in asociaciones:
            ultimo_hist = HistorialPrecioMaterial.query.filter_by(
                id_material_proveedor=a.id_material_proveedor
            ).order_by(HistorialPrecioMaterial.fecha_consulta.desc()).first()

            resultado.append({
                "id_material_proveedor": a.id_material_proveedor,
                "id_material": a.id_material,
                "nombre_material": a.material.nombre if a.material else "N/A",
                "proveedor": a.proveedor,
                "sku": a.sku,
                "nombre_producto": a.nombre_producto,
                "precio_actual": float(ultimo_hist.precio) if ultimo_hist else float(a.material.precio_material) if a.material else 0.0,
                "precio_lista": float(ultimo_hist.precio_lista) if (ultimo_hist and ultimo_hist.precio_lista) else None,
                "vendedor": ultimo_hist.vendedor if ultimo_hist else "N/A",
                "enlace": a.enlace or (ultimo_hist.enlace if ultimo_hist else None),
                "fecha_actualizacion": ultimo_hist.fecha_consulta.isoformat() if ultimo_hist else None
            })
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": f"Error al obtener resumen de precios: {str(e)}"}), 500


def api_historial_material(id_material):
    try:
        asociaciones = MaterialProveedor.query.filter_by(id_material=id_material).all()
        historial_completo = []
        for a in asociaciones:
            historiales = HistorialPrecioMaterial.query.filter_by(
                id_material_proveedor=a.id_material_proveedor
            ).order_by(HistorialPrecioMaterial.fecha_consulta.desc()).limit(30).all()

            for h in historiales:
                historial_completo.append({
                    "id_historial": h.id_historial,
                    "proveedor": a.proveedor,
                    "precio": float(h.precio),
                    "precio_lista": float(h.precio_lista) if h.precio_lista else None,
                    "vendedor": h.vendedor,
                    "fecha_consulta": h.fecha_consulta.isoformat(),
                    "enlace": h.enlace
                })

        return jsonify(historial_completo), 200
    except Exception as e:
        return jsonify({"error": f"Error al consultar historial de precios: {str(e)}"}), 500


def api_actualizar_precios():
    proveedor = request.args.get("proveedor", "todos")
    try:
        if proveedor in ["todos", "ambos", "all"]:
            res_easy = actualizar_precios_proveedor("easy_colombia")
            res_hc = actualizar_precios_proveedor("homecenter_colombia")
            return jsonify({
                "mensaje": "Actualización multitienda (Easy Colombia + Homecenter Colombia) completada con éxito.",
                "resumen": {
                    "easy_colombia": res_easy,
                    "homecenter_colombia": res_hc,
                    "procesados": (res_easy.get("procesados", 0) + res_hc.get("procesados", 0)),
                    "actualizados": (res_easy.get("actualizados", 0) + res_hc.get("actualizados", 0))
                }
            }), 200
        else:
            resumen = actualizar_precios_proveedor(proveedor)
            return jsonify({
                "mensaje": f"Actualización de precios para '{proveedor}' completada.",
                "resumen": resumen
            }), 200
    except Exception as e:
        return jsonify({"error": f"Error al ejecutar actualización de precios: {str(e)}"}), 500


def api_buscar_precios_vivo():
    termino = request.args.get("q", "").strip()
    if not termino:
        return jsonify([]), 200

    try:
        from app.services.precio_service import buscar_precios_vivo
        resultados = buscar_precios_vivo(termino)
        return jsonify(resultados), 200
    except Exception as e:
        return jsonify({"error": f"Error al buscar precios en vivo: {str(e)}"}), 500
