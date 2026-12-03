from flask import jsonify, Response
from app.services.reporte_service import obtener_estadisticas_dashboard, obtener_resumen_general
from app.services.pdf_service import generar_pdf_reporte_dashboard


def api_dashboard_stats():
    try:
        data = obtener_estadisticas_dashboard()
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Error al generar estadísticas: {str(e)}"}), 500


def api_resumen_reportes():
    try:
        data = obtener_resumen_general()
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Error al generar reporte: {str(e)}"}), 500


def api_descargar_pdf_reporte():
    """Descarga el reporte ejecutivo consolidado en formato PDF formal."""
    try:
        data = obtener_estadisticas_dashboard()
        pdf_bytes = generar_pdf_reporte_dashboard(data)
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": "inline; filename=reporte_consolidado.pdf"}
        )
    except Exception as e:
        return jsonify({"error": f"Error al generar PDF de reporte: {str(e)}"}), 500
