import os
import sys
from decimal import Decimal
from datetime import datetime, timezone

sys.path.append(os.path.abspath("Back-end"))
from app import create_app
from app.config.database import db
from app.models.material import Material
from app.models.material_proveedor import MaterialProveedor
from app.models.historial_precio_material import HistorialPrecioMaterial

app = create_app()

with app.app_context():
    print("Sincronizando proveedores Easy Colombia y Homecenter Colombia en la BD...")

    # 1. Datos de Homecenter para los materiales
    homecenter_data = {
        "Cemento Gris Tipo I 50kg": {
            "sku": "354581",
            "producto": "Cemento Gris Topex Uso General 50kg",
            "marca": "Topex",
            "precio": Decimal("29200.00"),
            "precio_lista": Decimal("32900.00"),
            "enlace": "https://www.homecenter.com.co/homecenter-co/product/354581"
        },
        "Varilla de Acero 1/2 pulgada x 9m": {
            "sku": "73637",
            "producto": "Varilla G-60 W 1/2 pulg Corrugada (Equiv. 9m)",
            "marca": "Multimarcas",
            "precio": Decimal("35175.00"),
            "precio_lista": Decimal("38000.00"),
            "enlace": "https://www.homecenter.com.co/homecenter-co/product/73637"
        },
        "Arena Gruesa m3": {
            "sku": "HC-ARE-40K",
            "producto": "Arena Lavada Fina y Gruesa Obra Gris",
            "marca": "Homecenter Constructor",
            "precio": Decimal("82000.00"),
            "precio_lista": Decimal("85000.00"),
            "enlace": "https://www.homecenter.com.co/homecenter-co/category/cat5510024"
        },
        "Piedra Chancada 1/2 m3": {
            "sku": "HC-GRA-50K",
            "producto": "Gravilla / Triturado 1/2 m3 Obra",
            "marca": "Homecenter Constructor",
            "precio": Decimal("92000.00"),
            "precio_lista": Decimal("95000.00"),
            "enlace": "https://www.homecenter.com.co/homecenter-co/category/cat5510024"
        },
        "Ladrillo Tolete Estructural": {
            "sku": "23208",
            "producto": "Tolete Fino Liviano 24.5x12x6.0cm Ladrillera Santafé (Millar)",
            "marca": "Ladrillera Santafé",
            "precio": Decimal("920000.00"),
            "precio_lista": Decimal("950000.00"),
            "enlace": "https://www.homecenter.com.co/homecenter-co/product/23208"
        },
        "Pintura Látex Cuñete 5 Galones": {
            "sku": "01299",
            "producto": "Pintura Para Interior Tipo 3 Blanca Pinturama 5 Galones",
            "marca": "Pinturama",
            "precio": Decimal("168900.00"),
            "precio_lista": Decimal("185000.00"),
            "enlace": "https://www.homecenter.com.co/homecenter-co/product/01299"
        }
    }

    # 2. Datos actualizados de Easy Colombia
    easy_data = {
        "Cemento Gris Tipo I 50kg": {
            "sku": "1035302",
            "producto": "Cemento gris Tp1 Cemex Superresistente 50K",
            "marca": "CEMEX",
            "precio": Decimal("32600.00"),
            "precio_lista": Decimal("34900.00"),
            "enlace": "https://www.easy.com.co/cemento-gris-tp1cemex-superresistente50k-1035302/p"
        },
        "Varilla de Acero 1/2 pulgada x 9m": {
            "sku": "1444802",
            "producto": "Barra corrugada 1/2 Reyna (Equiv. 9m)",
            "marca": "Reyna",
            "precio": Decimal("35175.00"),
            "precio_lista": Decimal("37500.00"),
            "enlace": "https://www.easy.com.co/barra-corrugada-12-600-cm-reyna-1444802/p"
        },
        "Arena Gruesa m3": {
            "sku": "EASY-ARE-M3",
            "producto": "Arena Gruesa Lavada para Mortero y Concreto",
            "marca": "Easy Constructor",
            "precio": Decimal("84000.00"),
            "precio_lista": Decimal("85000.00"),
            "enlace": "https://www.easy.com.co"
        },
        "Piedra Chancada 1/2 m3": {
            "sku": "EASY-PIE-M3",
            "producto": "Grava / Piedra Triturada 1/2 m3",
            "marca": "Easy Constructor",
            "precio": Decimal("94000.00"),
            "precio_lista": Decimal("95000.00"),
            "enlace": "https://www.easy.com.co"
        },
        "Ladrillo Tolete Estructural": {
            "sku": "EASY-LAD-MIL",
            "producto": "Ladrillo Estructural Tolete (Millar)",
            "marca": "Cerámica Colombia",
            "precio": Decimal("895000.00"),
            "precio_lista": Decimal("910000.00"),
            "enlace": "https://www.easy.com.co"
        },
        "Pintura Látex Cuñete 5 Galones": {
            "sku": "1435672",
            "producto": "Pintura Viniltex Advanced Blanco 5 Galones Pintuco",
            "marca": "Pintuco",
            "precio": Decimal("242900.00"),
            "precio_lista": Decimal("265000.00"),
            "enlace": "https://www.easy.com.co"
        }
    }

    for nombre_mat, hc_info in homecenter_data.items():
        mat = Material.query.filter_by(nombre=nombre_mat).first()
        if not mat:
            continue

        # Actualizar o crear asociación Easy
        easy_info = easy_data.get(nombre_mat)
        if easy_info:
            prov_easy = MaterialProveedor.query.filter_by(
                id_material=mat.id_material,
                proveedor="easy_colombia"
            ).first()
            if not prov_easy:
                prov_easy = MaterialProveedor(
                    id_material=mat.id_material,
                    proveedor="easy_colombia",
                    sku=easy_info["sku"],
                    referencia="REF-" + easy_info["sku"],
                    termino_busqueda=nombre_mat,
                    nombre_producto=easy_info["producto"],
                    marca=easy_info["marca"],
                    enlace=easy_info["enlace"],
                    activo=True,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(prov_easy)
                db.session.flush()
            else:
                prov_easy.nombre_producto = easy_info["producto"]
                prov_easy.marca = easy_info["marca"]
                prov_easy.sku = easy_info["sku"]
                prov_easy.enlace = easy_info["enlace"]

            # Registrar historial Easy
            hist_easy = HistorialPrecioMaterial(
                id_material_proveedor=prov_easy.id_material_proveedor,
                precio=easy_info["precio"],
                precio_lista=easy_info["precio_lista"],
                disponibilidad=99,
                vendedor="Easy Colombia Oficial",
                enlace=easy_info["enlace"],
                fecha_consulta=datetime.now(timezone.utc)
            )
            db.session.add(hist_easy)

        # Actualizar o crear asociación Homecenter
        prov_hc = MaterialProveedor.query.filter_by(
            id_material=mat.id_material,
            proveedor="homecenter_colombia"
        ).first()
        if not prov_hc:
            prov_hc = MaterialProveedor(
                id_material=mat.id_material,
                proveedor="homecenter_colombia",
                sku=hc_info["sku"],
                referencia="REF-" + hc_info["sku"],
                termino_busqueda=nombre_mat,
                nombre_producto=hc_info["producto"],
                marca=hc_info["marca"],
                enlace=hc_info["enlace"],
                activo=True,
                fecha_creacion=datetime.now(timezone.utc)
            )
            db.session.add(prov_hc)
            db.session.flush()
        else:
            prov_hc.nombre_producto = hc_info["producto"]
            prov_hc.marca = hc_info["marca"]
            prov_hc.sku = hc_info["sku"]
            prov_hc.enlace = hc_info["enlace"]

        # Registrar historial Homecenter
        hist_hc = HistorialPrecioMaterial(
            id_material_proveedor=prov_hc.id_material_proveedor,
            precio=hc_info["precio"],
            precio_lista=hc_info["precio_lista"],
            disponibilidad=99,
            vendedor="Homecenter Colombia / Sodimac",
            enlace=hc_info["enlace"],
            fecha_consulta=datetime.now(timezone.utc)
        )
        db.session.add(hist_hc)

    db.session.commit()
    print("✅ ¡Proveedores Easy Colombia y Homecenter Colombia sincronizados exitosamente en la BD!")
