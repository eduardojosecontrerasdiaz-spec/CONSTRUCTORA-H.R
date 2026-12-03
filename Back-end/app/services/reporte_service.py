from decimal import Decimal
from sqlalchemy import func
from app.config.database import db
from app.models.proyecto import Proyecto
from app.models.cliente import Cliente
from app.models.presupuesto import Presupuesto
from app.models.material import Material


def obtener_estadisticas_dashboard():
    total_proyectos = Proyecto.query.count()
    proyectos_activos = Proyecto.query.filter(
        Proyecto.estado.ilike("%activo%")
    ).count()

    total_clientes = Cliente.query.filter_by(estado="activo").count()
    total_presupuestos = Presupuesto.query.count()
    total_materiales = Material.query.filter_by(estado=True).count()

    # Suma de presupuestos
    suma_monto = db.session.query(func.sum(Presupuesto.monto_total)).scalar() or Decimal("0.00")

    # Proyectos recientes (5)
    proyectos_recientes = Proyecto.query.order_by(Proyecto.id_proyecto.desc()).limit(5).all()

    # Presupuestos recientes (5)
    presupuestos_recientes = Presupuesto.query.order_by(Presupuesto.id_presupuesto.desc()).limit(5).all()

    return {
        "resumen": {
            "total_proyectos": total_proyectos,
            "proyectos_activos": proyectos_activos,
            "total_clientes": total_clientes,
            "total_presupuestos": total_presupuestos,
            "total_materiales": total_materiales,
            "monto_total_presupuestado": float(suma_monto)
        },
        "proyectos_recientes": [p.to_dict() for p in proyectos_recientes],
        "presupuestos_recientes": [
            {
                "id_presupuesto": pr.id_presupuesto,
                "id_proyecto": pr.id_proyecto,
                "proyecto_nombre": pr.proyecto.nombre if pr.proyecto else "N/A",
                "cliente": pr.proyecto.cliente if pr.proyecto else "N/A",
                "monto_total": float(pr.monto_total),
                "categoria": pr.categoria,
                "estado": pr.estado,
                "fecha": pr.fecha.isoformat() if pr.fecha else None
            }
            for pr in presupuestos_recientes
        ]
    }


def obtener_resumen_general():
    return obtener_estadisticas_dashboard()
