import os
import sys
from datetime import datetime, timezone
from decimal import Decimal
from werkzeug.security import generate_password_hash

# Asegurar que se puede importar app desde el directorio Back-end
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config.database import db
from app.models.rol import Rol
from app.models.permiso import Permiso
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.proyecto import Proyecto
from app.models.material import Material
from app.models.material_proveedor import MaterialProveedor
from app.models.historial_precio_material import HistorialPrecioMaterial
from app.models.presupuesto import Presupuesto
from app.models.detalle_presupuesto import DetallePresupuesto
from app.models.plantilla import Plantilla
from app.models.detalle_plantilla import DetallePlantilla
from app.models.ingreso import Ingreso
from app.models.egreso import Egreso
from app.models.auditoria import Auditoria
from app.models.notificacion import Notificacion


def seed_database():
    app = create_app()
    with app.app_context():
        print("Verificando y creando tablas si no existen...")
        db.create_all()

        # 1. ROLES
        roles_datos = [
            ("Administrador", "Acceso total y administración del sistema"),
            ("Ingeniero", "Gestión de proyectos, presupuestos y materiales"),
            ("Operador", "Visualización y consulta de proyectos y presupuestos")
        ]

        roles_map = {}
        for nombre, desc in roles_datos:
            rol = Rol.query.filter_by(nombre=nombre).first()
            if not rol:
                rol = Rol(nombre=nombre, descripcion=desc, estado=True)
                db.session.add(rol)
                db.session.flush()
                print(f" Rol creado: {nombre}")
            roles_map[nombre] = rol

        db.session.commit()

        # 2. USUARIOS DEMO PARA CADA ROL
        usuarios_datos = [
            ("admin@constructora-hr.com", "admin123", "Juan", "Rodríguez", "Administrador"),
            ("ingeniero@constructora-hr.com", "ingeniero123", "Mateo", "Vargas", "Ingeniero"),
            ("operador@constructora-hr.com", "operador123", "Laura", "Gómez", "Operador"),
        ]

        usuarios_map = {}
        for email, psw, nom, ape, rol_nom in usuarios_datos:
            usr = Usuario.query.filter_by(correo=email).first()
            if not usr:
                usr = Usuario(
                    id_rol=roles_map[rol_nom].id_rol,
                    nombre=nom,
                    apellido=ape,
                    correo=email,
                    contrasena=generate_password_hash(psw),
                    estado=True,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(usr)
                db.session.flush()
                print(f" Usuario creado: {email} (Rol: {rol_nom}, contraseña: {psw})")
            else:
                print(f" Usuario ya existe: {email}")
            usuarios_map[rol_nom] = usr

        admin_user = usuarios_map["Administrador"]
        ingeniero_user = usuarios_map["Ingeniero"]
        operador_user = usuarios_map["Operador"]

        db.session.commit()

        # 3. CLIENTES
        clientes_datos = [
            ("Carlos Mendoza", "+57 310 987 6543", "carlos.mendoza@email.com", "Calle 127 # 45-20", "Bogotá", "1024587123"),
            ("Ana Torres", "+57 315 432 1876", "ana.torres@email.com", "Carrera 43A # 1-50", "Medellín", "1032890456"),
            ("Roberto Silva", "+57 320 678 9123", "roberto.silva@email.com", "Avenida 6N # 28-30", "Cali", "1045678901")
        ]

        clientes_map = {}
        for nombre, tel, correo, dir_, ciudad, doc in clientes_datos:
            cliente = Cliente.query.filter_by(correo=correo).first()
            if not cliente:
                cliente = Cliente(
                    id_usuario=admin_user.id_usuario,
                    nombre=nombre,
                    telefono=tel,
                    correo=correo,
                    direccion=dir_,
                    ciudad=ciudad,
                    tipo_cliente="persona",
                    tipo_documento="CC",
                    numero_documento=doc,
                    estado="activo",
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(cliente)
                db.session.flush()
                print(f" Cliente creado: {nombre}")
            else:
                cliente.numero_documento = doc
            clientes_map[nombre] = cliente

        db.session.commit()

        # 4. PROYECTOS
        proyectos_datos = [
            (
                "Casa de 2 pisos - Suba, Bogotá",
                "Construcción completa de vivienda unifamiliar de 2 niveles y terraza.",
                "Carlos Mendoza",
                "Suba, Bogotá",
                "activo",
                160.0,
                admin_user
            ),
            (
                "Remodelación Apartamento - El Poblado",
                "Remodelación de acabados arquitectónicos, pisos y ampliación de cocina.",
                "Ana Torres",
                "El Poblado, Medellín",
                "por-confirmar",
                85.0,
                admin_user
            ),
            (
                "Bodega Logística Industrial - Yumbo",
                "Adecuación estructural y pavimentación de patio de maniobras.",
                "Roberto Silva",
                "Yumbo, Valle del Cauca",
                "activo",
                320.0,
                ingeniero_user
            )
        ]

        proyectos_map = {}
        for nombre, desc, cli_nombre, ubi, est, area, dueno_usuario in proyectos_datos:
            proy = Proyecto.query.filter_by(nombre=nombre).first()
            cli_obj = clientes_map.get(cli_nombre) or Cliente.query.filter_by(nombre=cli_nombre).first()
            id_cli = cli_obj.id_cliente if cli_obj else None

            if not proy:
                proy = Proyecto(
                    id_usuario=dueno_usuario.id_usuario,
                    id_cliente=id_cli,
                    nombre=nombre,
                    descripcion=desc,
                    cliente=cli_nombre,
                    ubicacion=ubi,
                    area_m2=area,
                    estado=est,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(proy)
                db.session.flush()
                print(f" Proyecto creado: {nombre} (Cliente ID: {id_cli}, Dueño: {dueno_usuario.correo})")
            else:
                proy.area_m2 = area
                if id_cli and not proy.id_cliente:
                    proy.id_cliente = id_cli
            proyectos_map[nombre] = proy

        db.session.commit()

        # 5. MATERIALES Y PROVEEDOR EASY (EN PESOS COLOMBIANOS - COP)
        materiales_datos = [
            ("Cemento Gris Tipo I 50kg", "Bolsa de cemento pórtland para estructuras", "BOLSA", Decimal("34900.00"), "cemento gris", "SKU-EASY-CEM-01"),
            ("Varilla de Acero 1/2 pulgada x 9m", "Acero corrugado grado 60 para construcción", "VARILLA", Decimal("52000.00"), "varilla acero 1/2", "SKU-EASY-VAR-02"),
            ("Arena Gruesa m3", "Arena lavada para asentado de muros y concreto", "M3", Decimal("85000.00"), "arena gruesa", "SKU-EASY-ARE-03"),
            ("Piedra Chancada 1/2 m3", "Agregado grueso para mezcla de concreto estructural", "M3", Decimal("95000.00"), "piedra chancada", "SKU-EASY-PIE-04"),
            ("Ladrillo Tolete Estructural", "Ladrillo de arcilla cocida para muros portantes", "MILLAR", Decimal("890000.00"), "ladrillo tolete", "SKU-EASY-LAD-05"),
            ("Pintura Látex Cuñete 5 Galones", "Pintura lavable para interiores y fachadas", "CUÑETE", Decimal("210000.00"), "pintura latex blanca", "SKU-EASY-PIN-06"),
            # 14 Insumos esenciales de construcción adicionales en Colombia
            ("Varilla Corrugada 3/8 pulgada x 6m", "Varilla corrugada de acero para refuerzo estructural", "VARILLA", Decimal("24500.00"), "varilla corrugada 3/8", "SKU-EASY-VAR-07"),
            ("Alambre Negro Recocido Calibre 18", "Alambre recocido para amarre de varillas y estribos", "KG", Decimal("8500.00"), "alambre negro recocido", "SKU-EASY-ALM-08"),
            ("Malla Electrosoldada 15x15cm 4mm", "Malla electrosoldada para losas y pisos de concreto", "PAÑO", Decimal("98000.00"), "malla electrosoldada 15x15", "SKU-EASY-MAL-09"),
            ("Bloque de Cemento Estructural #4", "Bloque de concreto para mampostería estructural", "UNIDAD", Decimal("3200.00"), "bloque cemento estructural", "SKU-EASY-BLO-10"),
            ("Mortero Listo para Pañete y Pega 40kg", "Mortero seco premezclado para pañete y pega de ladrillos", "BULTO", Decimal("24000.00"), "mortero listo 40kg", "SKU-EASY-MOR-11"),
            ("Estuco Plástico Interior/Exterior Cuñete 5 Galones", "Estuco plástico listo para usar de alta adherencia", "CUÑETE", Decimal("95000.00"), "estuco plastico cunete", "SKU-EASY-EST-12"),
            ("Cerámica Piso Tráfico Medio", "Piso cerámico para interiores de tráfico residencial y comercial", "M2", Decimal("36000.00"), "ceramica piso trafico medio", "SKU-EASY-CER-13"),
            ("Pegacor Adhesivo Cerámico 25kg", "Adhesivo cementicio para instalación de enchapes y pisos", "BULTO", Decimal("28500.00"), "pegacor 25kg", "SKU-EASY-PEG-14"),
            ("Boquilla Fragua para Cerámica 2kg", "Boquilla de relleno para juntas de cerámica y porcelanato", "BOLSA", Decimal("11000.00"), "boquilla ceramica 2kg", "SKU-EASY-BOQ-15"),
            ("Lámina Cielo Raso PVC Blanco", "Lámina machihembrada de PVC para cielo raso", "UNIDAD", Decimal("32000.00"), "lamina cielo raso pvc", "SKU-EASY-PVC-16"),
            ("Tubo PVC Sanitario 4 pulgadas x 6m", "Tubería sanitaria PVC para aguas servidas y lluvias", "TUBO", Decimal("68000.00"), "tubo pvc sanitario 4", "SKU-EASY-TUB-17"),
            ("Tubo PVC Presión Agua Fría 1/2 pulgada x 6m", "Tubería de presión PVC para distribución de agua potable", "TUBO", Decimal("14500.00"), "tubo pvc presion 1/2", "SKU-EASY-TUB-18"),
            ("Cable Eléctrico THHN Calibre 12 Rollo 100m", "Cable de cobre monopolar aislado para instalaciones eléctricas", "ROLLO", Decimal("245000.00"), "cable thhn 12 100m", "SKU-EASY-CAB-19"),
            ("Tomacorriente Doble con Polo a Tierra", "Tomacorriente doble con polo a tierra 15A 125V", "UNIDAD", Decimal("12000.00"), "tomacorriente doble polo a tierra", "SKU-EASY-TOM-20")
        ]

        materiales_map = {}
        for nombre, desc, um, precio, query_search, sku in materiales_datos:
            mat = Material.query.filter_by(nombre=nombre).first()
            if not mat:
                mat = Material(
                    nombre=nombre,
                    descripcion=desc,
                    unidad_medida=um,
                    precio_material=precio,
                    estado=True,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(mat)
                db.session.flush()
                print(f" Material creado: {nombre}")

                # Vinculación con proveedor Easy Colombia
                prov = MaterialProveedor(
                    id_material=mat.id_material,
                    proveedor="easy_colombia",
                    sku=sku,
                    referencia="REF-" + sku,
                    termino_busqueda=query_search,
                    nombre_producto=nombre + " (Easy Colombia)",
                    marca="Easy Constructor",
                    activo=True,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(prov)
                db.session.flush()

                # Historial de precio inicial en Pesos Colombianos (COP)
                hist = HistorialPrecioMaterial(
                    id_material_proveedor=prov.id_material_proveedor,
                    precio=precio * Decimal("0.96"),  # Precio competitivo con descuento
                    precio_lista=precio,
                    disponibilidad=120,
                    vendedor="Easy Colombia Oficial",
                    fecha_consulta=datetime.now(timezone.utc)
                )
                db.session.add(hist)

            materiales_map[nombre] = mat

        db.session.commit()

        # 6. PRESUPUESTO INICIAL DE EJEMPLO (COP)
        proy_casa = proyectos_map.get("Casa de 2 pisos - Suba, Bogotá")
        if proy_casa and Presupuesto.query.filter_by(id_proyecto=proy_casa.id_proyecto).count() == 0:
            cemento = materiales_map["Cemento Gris Tipo I 50kg"]
            acero = materiales_map["Varilla de Acero 1/2 pulgada x 9m"]
            arena = materiales_map["Arena Gruesa m3"]

            cant_cemento, p_cemento = Decimal("100.00"), Decimal("34900.00")
            cant_acero, p_acero = Decimal("60.00"), Decimal("52000.00")
            cant_arena, p_arena = Decimal("15.00"), Decimal("85000.00")

            subtotal_cemento = cant_cemento * p_cemento
            subtotal_acero = cant_acero * p_acero
            subtotal_arena = cant_arena * p_arena
            monto_total = subtotal_cemento + subtotal_acero + subtotal_arena

            presupuesto = Presupuesto(
                id_proyecto=proy_casa.id_proyecto,
                fecha=datetime.now(timezone.utc),
                monto_total=monto_total,
                categoria="Estructuras y Cimentación",
                estado="aprobado"
            )
            db.session.add(presupuesto)
            db.session.flush()

            det1 = DetallePresupuesto(
                id_presupuesto=presupuesto.id_presupuesto,
                id_material=cemento.id_material,
                cantidad=cant_cemento,
                precio_unitario=p_cemento,
                subtotal=subtotal_cemento
            )
            det2 = DetallePresupuesto(
                id_presupuesto=presupuesto.id_presupuesto,
                id_material=acero.id_material,
                cantidad=cant_acero,
                precio_unitario=p_acero,
                subtotal=subtotal_acero
            )
            det3 = DetallePresupuesto(
                id_presupuesto=presupuesto.id_presupuesto,
                id_material=arena.id_material,
                cantidad=cant_arena,
                precio_unitario=p_arena,
                subtotal=subtotal_arena
            )
            db.session.add_all([det1, det2, det3])
            db.session.commit()
            print(f" Presupuesto inicial creado para {proy_casa.nombre} por total COP $ {monto_total:,.0f}")

        # 7. PLANTILLAS DE RENDIMIENTO POR M²
        plantillas_datos = [
            {
                "nombre": "Mampostería y Muros en Ladrillo (por m²)",
                "descripcion": "Rendimiento estándar para levantamiento de muros en ladrillo tolete con mortero.",
                "detalles": [
                    ("Ladrillo Tolete Estructural", Decimal("0.038"), Decimal("890000.00")),
                    ("Cemento Gris Tipo I 50kg", Decimal("0.25"), Decimal("34900.00")),
                    ("Arena Gruesa m3", Decimal("0.025"), Decimal("85000.00")),
                ]
            },
            {
                "nombre": "Estructura y Cimentación de Concreto (por m²)",
                "descripcion": "Cálculo para losas y elementos estructurales con refuerzo de acero y vaciado.",
                "detalles": [
                    ("Cemento Gris Tipo I 50kg", Decimal("0.80"), Decimal("34900.00")),
                    ("Varilla de Acero 1/2 pulgada x 9m", Decimal("1.20"), Decimal("52000.00")),
                    ("Arena Gruesa m3", Decimal("0.06"), Decimal("85000.00")),
                    ("Piedra Chancada 1/2 m3", Decimal("0.08"), Decimal("95000.00")),
                ]
            },
            {
                "nombre": "Acabados, Estuco y Pintura (por m²)",
                "descripcion": "Pintura y enlucido de muros interiores a dos manos.",
                "detalles": [
                    ("Pintura Látex Cuñete 5 Galones", Decimal("0.015"), Decimal("210000.00")),
                    ("Cemento Gris Tipo I 50kg", Decimal("0.05"), Decimal("34900.00")),
                    ("Arena Gruesa m3", Decimal("0.008"), Decimal("85000.00")),
                ]
            }
        ]

        for p_info in plantillas_datos:
            plantilla = Plantilla.query.filter_by(nombre=p_info["nombre"]).first()
            if not plantilla:
                plantilla = Plantilla(
                    id_usuario=admin_user.id_usuario,
                    nombre=p_info["nombre"],
                    descripcion=p_info["descripcion"],
                    estado=True,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(plantilla)
                db.session.flush()

                for mat_nombre, cant, prec in p_info["detalles"]:
                    mat = materiales_map.get(mat_nombre)
                    if mat:
                        sub = cant * prec
                        det = DetallePlantilla(
                            id_plantilla=plantilla.id_plantilla,
                            id_material=mat.id_material,
                            cantidad=cant,
                            precio_unitario=prec,
                            subtotal=sub
                        )
                        db.session.add(det)

                db.session.commit()
                print(f" Plantilla creada: {plantilla.nombre}")

        # 8. INGRESOS FINANCIEROS (FLUJO DE CAJA DEMO)
        if Ingreso.query.count() == 0 and proy_casa:
            ingresos_datos = [
                (proy_casa.id_proyecto, "Anticipo de contrato (30%) - Cliente Carlos Mendoza", Decimal("45000000.00")),
                (proy_casa.id_proyecto, "Desembolso contra avance hito cimentación estructural", Decimal("28500000.00")),
                (proy_edificio.id_proyecto, "Anticipo inicial de obra de remodelación y acabados", Decimal("15000000.00")),
            ]
            for pid, conc, monto in ingresos_datos:
                ing = Ingreso(
                    id_proyecto=pid,
                    concepto=conc,
                    monto=monto,
                    fecha=datetime.now(timezone.utc),
                    estado=True
                )
                db.session.add(ing)
            db.session.commit()
            print(" Ingresos financieros iniciales registrados para flujo de caja.")

        # 9. EGRESOS FINANCIEROS (COSTOS OPERATIVOS DEMO)
        if Egreso.query.count() == 0 and proy_casa:
            egresos_datos = [
                (proy_casa.id_proyecto, "Compra mayorista de Cemento Gris Tipo I (250 bultos) - Easy", Decimal("8725000.00")),
                (proy_casa.id_proyecto, "Adquisición de varilla corrugada 1/2 pulgada y estribos 3/8", Decimal("16400000.00")),
                (proy_casa.id_proyecto, "Pago nómina y jornales cuadrilla de oficiales y ayudantes", Decimal("7600000.00")),
                (proy_casa.id_proyecto, "Fletes y transporte de materiales de cantera (Arena y Gravilla)", Decimal("1850000.00")),
                (proy_edificio.id_proyecto, "Alquiler de andamios certificados y herramientas eléctricas", Decimal("2200000.00")),
            ]
            for pid, conc, monto in egresos_datos:
                eg = Egreso(
                    id_proyecto=pid,
                    concepto=conc,
                    monto=monto,
                    fecha=datetime.now(timezone.utc),
                    estado=True
                )
                db.session.add(eg)
            db.session.commit()
            print(" Egresos financieros iniciales registrados.")

        # 10. BITÁCORA DE AUDITORÍA FORENSE DEMO
        if Auditoria.query.count() == 0 and admin_user:
            auditorias_datos = [
                ("CREAR", "proyecto", proy_casa.id_proyecto, f"Apertura del proyecto de obra civil: {proy_casa.nombre}"),
                ("CREAR", "presupuesto", 1, "Cálculo inicial paramétrico por m² aplicado mediante plantilla 'Estructura y Cimentación'"),
                ("APROBAR", "presupuesto", 1, "Validación y aprobación técnica del presupuesto por la Dirección de Obra"),
                ("ACTUALIZAR", "precio_material", 1, "Sincronización automatizada de precios mediante scraper Playwright (Easy Colombia)"),
                ("CREAR", "ingreso", 1, "Registro contable de anticipo bancario del cliente por COP $45,000,000"),
                ("LOGIN", "autenticacion", admin_user.id_usuario, "Acceso administrativo con autenticación segura mediante JWT"),
            ]
            for acc, ent, id_ent, desc in auditorias_datos:
                aud = Auditoria(
                    id_usuario=admin_user.id_usuario,
                    accion=acc,
                    entidad=ent,
                    id_entidad=id_ent,
                    descripcion=desc,
                    fecha=datetime.now(timezone.utc)
                )
                db.session.add(aud)
            db.session.commit()
            print(" Bitácora de auditoría forense inicial poblada.")

        # 11. NOTIFICACIONES OPERATIVAS DEMO
        if Notificacion.query.count() == 0 and admin_user:
            notificaciones_datos = [
                ("ALERTA_MERCADO", "Variación de precios detectada en catálogo de acero (+2.4%). Se sugiere revisar márgenes.", "SISTEMA", False),
                ("PRESUPUESTO_APROBADO", f"El presupuesto base para '{proy_casa.nombre}' fue aprobado formalmente.", "SISTEMA", False),
                ("FINANZAS", "Anticipo de obra confirmado en tesorería por COP $45,000,000.", "SISTEMA", True),
            ]
            for tipo, msg, canal, estado in notificaciones_datos:
                notif = Notificacion(
                    id_usuario=admin_user.id_usuario,
                    tipo=tipo,
                    mensaje=msg,
                    canal=canal,
                    estado=estado,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(notif)
            db.session.commit()
            print(" Notificaciones operativas iniciales creadas.")

        print("\n=== SEMILLAS COMPLETADAS EXITOSAMENTE ===")
        print("Credenciales por defecto por rol:")
        print(" [Administrador] -> Usuario: admin@constructora-hr.com    | Clave: admin123")
        print(" [Ingeniero]     -> Usuario: ingeniero@constructora-hr.com| Clave: ingeniero123")
        print(" [Operador]      -> Usuario: operador@constructora-hr.com | Clave: operador123")


if __name__ == "__main__":
    seed_database()
