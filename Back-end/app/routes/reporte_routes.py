from flask import Blueprint
from app.controllers.reporte_controller import (
    api_dashboard_stats,
    api_resumen_reportes,
    api_descargar_pdf_reporte,
)
from app.utils.decorators import token_required

reporte_bp = Blueprint("reporte", __name__)

reporte_bp.route("/reportes/dashboard", methods=["GET"])(token_required(api_dashboard_stats))
reporte_bp.route("/reportes/resumen", methods=["GET"])(token_required(api_resumen_reportes))
reporte_bp.route("/reportes/pdf", methods=["GET"])(token_required(api_descargar_pdf_reporte))
