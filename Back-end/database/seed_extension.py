import os
import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal

# Asegurar import de app desde Back-end
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config.database import db
from app.models.proyecto import Proyecto
from app.models.usuario import Usuario
from app.models.ingreso import Ingreso
from app.models.egreso import Egreso
from app.models.auditoria import Auditoria
from app.models.notificacion import Notificacion


def populate_demo_finanzas_y_auditoria():
    app = create_app()
    with app.app_context():
        proyectos = Proyecto.query.all()
        if not proyectos:
            print("No se encontraron proyectos. Ejecute primero seed.py.")
            return

        proy_casa = proyectos[0]
        proy_alt = proyectos[1] if len(proyectos) > 1 else proyectos[0]

        admin = Usuario.query.filter_by(correo="admin@constructora-hr.com").first()
        if not admin:
            admin = Usuario.query.first()

        print("Poblando datos financieros (Ingresos)...")
        if Ingreso.query.count() == 0:
            ahora = datetime.now(timezone.utc)
            ingresos_datos = [
                (proy_casa.id_proyecto, "Anticipo de contrato (30%) - Cliente Carlos Mendoza", Decimal("45000000.00"), ahora - timedelta(days=20)),
                (proy_casa.id_proyecto, "Desembolso contra avance hito cimentación estructural", Decimal("28500000.00"), ahora - timedelta(days=10)),
                (proy_alt.id_proyecto, "Anticipo inicial de obra de remodelación comercial", Decimal("15000000.00"), ahora - timedelta(days=5)),
            ]
            for pid, conc, monto, f in ingresos_datos:
                ing = Ingreso(
                    id_proyecto=pid,
                    concepto=conc,
                    monto=monto,
                    fecha=f,
                    estado=True
                )
                db.session.add(ing)
            db.session.commit()
            print(f"  -> {len(ingresos_datos)} ingresos creados.")
        else:
            print("  -> Ingresos ya poblados.")

        print("Poblando datos financieros (Egresos)...")
        if Egreso.query.count() == 0:
            ahora = datetime.now(timezone.utc)
            egresos_datos = [
                (proy_casa.id_proyecto, "Compra mayorista de Cemento Gris Tipo I (250 bultos) - Easy", Decimal("8725000.00"), ahora - timedelta(days=18)),
                (proy_casa.id_proyecto, "Adquisición de varilla corrugada 1/2 pulgada y estribos 3/8", Decimal("16400000.00"), ahora - timedelta(days=14)),
                (proy_casa.id_proyecto, "Pago nómina y jornales cuadrilla de oficiales y ayudantes (Quincena)", Decimal("7600000.00"), ahora - timedelta(days=7)),
                (proy_casa.id_proyecto, "Fletes y transporte de materiales de cantera (Arena y Gravilla)", Decimal("1850000.00"), ahora - timedelta(days=3)),
                (proy_alt.id_proyecto, "Alquiler de andamios certificados y herramientas eléctricas", Decimal("2200000.00"), ahora - timedelta(days=2)),
            ]
            for pid, conc, monto, f in egresos_datos:
                eg = Egreso(
                    id_proyecto=pid,
                    concepto=conc,
                    monto=monto,
                    fecha=f,
                    estado=True
                )
                db.session.add(eg)
            db.session.commit()
            print(f"  -> {len(egresos_datos)} egresos creados.")
        else:
            print("  -> Egresos ya poblados.")

        print("Poblando bitácora de Auditoría forense...")
        if Auditoria.query.count() == 0 and admin:
            ahora = datetime.now(timezone.utc)
            auditorias_datos = [
                ("CREAR", "proyecto", proy_casa.id_proyecto, f"Apertura del proyecto de obra civil: {proy_casa.nombre}", ahora - timedelta(days=25)),
                ("CREAR", "presupuesto", 1, "Cálculo inicial paramétrico por m² aplicado mediante plantilla 'Estructura y Cimentación'", ahora - timedelta(days=22)),
                ("APROBAR", "presupuesto", 1, "Validación y aprobación técnica del presupuesto por la Dirección de Obra", ahora - timedelta(days=21)),
                ("ACTUALIZAR", "precio_material", 1, "Sincronización automatizada de precios de mercado mediante scraper Playwright (Easy Colombia)", ahora - timedelta(days=15)),
                ("CREAR", "ingreso", 1, "Registro de anticipo bancario del cliente por COP $45,000,000", ahora - timedelta(days=12)),
                ("CREAR", "egreso", 1, "Registro contable de compra de insumos estructurales", ahora - timedelta(days=8)),
                ("LOGIN", "autenticacion", admin.id_usuario, "Acceso administrativo con autenticación de dos factores / JWT seguro", ahora - timedelta(hours=2)),
            ]
            for acc, ent, id_ent, desc, f in auditorias_datos:
                aud = Auditoria(
                    id_usuario=admin.id_usuario,
                    accion=acc,
                    entidad=ent,
                    id_entidad=id_ent,
                    descripcion=desc,
                    fecha=f
                )
                db.session.add(aud)
            db.session.commit()
            print(f"  -> {len(auditorias_datos)} registros de auditoría creados.")
        else:
            print("  -> Auditoría ya poblada.")

        print("Poblando Notificaciones operativas...")
        if Notificacion.query.count() == 0 and admin:
            ahora = datetime.now(timezone.utc)
            notificaciones_datos = [
                ("ALERTA_MERCADO", "Variación de precios detectada en catálogo de acero (+2.4%). Se sugiere revisar márgenes de presupuestos vigentes.", "SISTEMA", False, ahora - timedelta(hours=4)),
                ("PRESUPUESTO_APROBADO", f"El presupuesto base para '{proy_casa.nombre}' fue aprobado formalmente.", "SISTEMA", False, ahora - timedelta(days=1)),
                ("FINANZAS", "Anticipo de obra confirmado en tesorería por COP $45,000,000.", "SISTEMA", True, ahora - timedelta(days=3)),
            ]
            for tipo, msg, canal, estado, f in notificaciones_datos:
                notif = Notificacion(
                    id_usuario=admin.id_usuario,
                    tipo=tipo,
                    mensaje=msg,
                    canal=canal,
                    estado=estado,
                    fecha_creacion=f
                )
                db.session.add(notif)
            db.session.commit()
            print(f"  -> {len(notificaciones_datos)} notificaciones creadas.")
        else:
            print("  -> Notificaciones ya pobladas.")

        print("=== POBLACIÓN COMPLEMENTARIA FINALIZADA CON ÉXITO ===")


if __name__ == "__main__":
    populate_demo_finanzas_y_auditoria()
