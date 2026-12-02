import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.config.database import db
from app.models.plantilla import Plantilla
from app.models.material import Material
from app.models.proyecto import Proyecto
from app.models.presupuesto import Presupuesto
from app.models.detalle_presupuesto import DetallePresupuesto

DOS_DECIMALES = Decimal("0.01")
CERO = Decimal("0.00")

# Matriz de coeficientes de rendimiento por m² según tipo de obra y etapa
MATRIZ_RENDIMIENTOS = {
    "vivienda": {
        "Estructuras": [
            ("Cemento Gris Tipo I 50kg", 0.45),
            ("Arena Gruesa m3", 0.06),
            ("Piedra Chancada 1/2 m3", 0.08),
            ("Varilla de Acero 1/2 pulgada x 9m", 0.35),
            ("Varilla Corrugada 3/8 pulgada x 6m", 0.45),
            ("Malla Electrosoldada 15x15cm 4mm", 0.10),
            ("Alambre Negro Recocido Calibre 18", 0.25),
        ],
        "Mampostería": [
            ("Ladrillo Tolete Estructural", 0.05),
            ("Bloque de Cemento Estructural #4", 12.0),
            ("Mortero Listo para Pañete y Pega 40kg", 0.60),
        ],
        "Acabados": [
            ("Cerámica Piso Tráfico Medio", 1.05),
            ("Pegacor Adhesivo Cerámico 25kg", 0.22),
            ("Boquilla Fragua para Cerámica 2kg", 0.10),
            ("Estuco Plástico Interior/Exterior Cuñete 5 Galones", 0.08),
            ("Pintura Látex Cuñete 5 Galones", 0.06),
            ("Lámina Cielo Raso PVC Blanco", 0.60),
        ],
        "Redes": [
            ("Tubo PVC Sanitario 4 pulgadas x 6m", 0.08),
            ("Tubo PVC Presión Agua Fría 1/2 pulgada x 6m", 0.15),
            ("Cable Eléctrico THHN Calibre 12 Rollo 100m", 0.04),
            ("Tomacorriente Doble con Polo a Tierra", 0.18),
        ],
    },
    "bodega_industrial": {
        "Estructuras": [
            ("Cemento Gris Tipo I 50kg", 0.65),
            ("Arena Gruesa m3", 0.09),
            ("Piedra Chancada 1/2 m3", 0.12),
            ("Varilla de Acero 1/2 pulgada x 9m", 0.40),
            ("Varilla Corrugada 3/8 pulgada x 6m", 0.30),
            ("Malla Electrosoldada 15x15cm 4mm", 0.22),
            ("Alambre Negro Recocido Calibre 18", 0.30),
        ],
        "Mampostería": [
            ("Bloque de Cemento Estructural #4", 8.0),
            ("Mortero Listo para Pañete y Pega 40kg", 0.35),
        ],
        "Acabados": [
            ("Pintura Látex Cuñete 5 Galones", 0.04),
        ],
        "Redes": [
            ("Tubo PVC Sanitario 4 pulgadas x 6m", 0.06),
            ("Tubo PVC Presión Agua Fría 1/2 pulgada x 6m", 0.08),
            ("Cable Eléctrico THHN Calibre 12 Rollo 100m", 0.05),
            ("Tomacorriente Doble con Polo a Tierra", 0.12),
        ],
    },
    "edificio": {
        "Estructuras": [
            ("Cemento Gris Tipo I 50kg", 0.60),
            ("Arena Gruesa m3", 0.08),
            ("Piedra Chancada 1/2 m3", 0.10),
            ("Varilla de Acero 1/2 pulgada x 9m", 0.55),
            ("Varilla Corrugada 3/8 pulgada x 6m", 0.65),
            ("Malla Electrosoldada 15x15cm 4mm", 0.15),
            ("Alambre Negro Recocido Calibre 18", 0.40),
        ],
        "Mampostería": [
            ("Ladrillo Tolete Estructural", 0.06),
            ("Bloque de Cemento Estructural #4", 14.0),
            ("Mortero Listo para Pañete y Pega 40kg", 0.70),
        ],
        "Acabados": [
            ("Cerámica Piso Tráfico Medio", 1.10),
            ("Pegacor Adhesivo Cerámico 25kg", 0.25),
            ("Boquilla Fragua para Cerámica 2kg", 0.12),
            ("Estuco Plástico Interior/Exterior Cuñete 5 Galones", 0.10),
            ("Pintura Látex Cuñete 5 Galones", 0.08),
            ("Lámina Cielo Raso PVC Blanco", 0.80),
        ],
        "Redes": [
            ("Tubo PVC Sanitario 4 pulgadas x 6m", 0.12),
            ("Tubo PVC Presión Agua Fría 1/2 pulgada x 6m", 0.20),
            ("Cable Eléctrico THHN Calibre 12 Rollo 100m", 0.06),
            ("Tomacorriente Doble con Polo a Tierra", 0.25),
        ],
    },
    "remodelacion": {
        "Mampostería": [
            ("Mortero Listo para Pañete y Pega 40kg", 0.20),
        ],
        "Acabados": [
            ("Cerámica Piso Tráfico Medio", 1.05),
            ("Pegacor Adhesivo Cerámico 25kg", 0.22),
            ("Boquilla Fragua para Cerámica 2kg", 0.10),
            ("Estuco Plástico Interior/Exterior Cuñete 5 Galones", 0.09),
            ("Pintura Látex Cuñete 5 Galones", 0.07),
            ("Lámina Cielo Raso PVC Blanco", 0.50),
        ],
        "Redes": [
            ("Cable Eléctrico THHN Calibre 12 Rollo 100m", 0.02),
            ("Tomacorriente Doble con Polo a Tierra", 0.10),
        ],
    },
}

# Unidades discretas que en construcción se compran en piezas/unidades enteras
UNIDADES_DISCRETAS = {
    "BOLSA", "BOLSAS",
    "VARILLA", "VARILLAS",
    "UNIDAD", "UNIDADES", "UND",
    "MILLAR", "MILLARES",
    "CUÑETE", "CUÑETES",
    "PIEZA", "PIEZAS", "PZA",
    "BALDE", "BALDES",
    "CAJA", "CAJAS",
    "TUBO", "TUBOS",
    "LAMINA", "LAMINAS",
    "PLACA", "PLACAS",
    "LADRILLO", "LADRILLOS",
    "PAÑO", "PAÑOS",
    "BULTO", "BULTOS",
    "ROLLO", "ROLLOS"
}


def _a_decimal(valor, nombre_campo):
    """Convierte de forma segura un valor numérico a Decimal."""
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"El campo '{nombre_campo}' debe ser un valor numérico válido.")

    if not numero.is_finite():
        raise ValueError(f"El campo '{nombre_campo}' debe ser un número finito.")

    return numero


def calcular_materiales_por_area(
    area_m2,
    id_plantilla=None,
    desperdicio_pct=5.0,
    tipo_obra=None,
    nivel_acabado="completo",
    categoria=None
):
    """
    Calcula los materiales y presupuesto estimado basado en:
      - Modo plantilla (legacy): id_plantilla especificado sin tipo_obra.
      - Modo paramétrico (multi-obra): tipo_obra especificado ('vivienda', 'bodega_industrial', 'edificio', 'remodelacion', 'por_etapa').

    Parámetros:
      - area_m2: Área total de trabajo en m² (debe ser mayor a 0).
      - id_plantilla: ID de la plantilla de materiales base (modo legacy).
      - desperdicio_pct: Porcentaje de desperdicio a aplicar (ej. 5 o 0.05 para 5%, 10 para 10%).
      - tipo_obra: 'vivienda', 'bodega_industrial', 'edificio', 'remodelacion', 'por_etapa'.
      - nivel_acabado: 'obra_gris', 'estandar', 'completo'.
      - categoria: Etapa opcional a filtrar ('Estructuras', 'Mampostería', 'Acabados', 'Redes').

    Retorna:
      Diccionario con el detalle de materiales calculados, cantidades sugeridas y costo total estimado.
    """
    area_dec = _a_decimal(area_m2, "area_m2")
    if area_dec <= CERO:
        raise ValueError("El área de trabajo (m²) debe ser un número mayor a cero.")

    desp_dec = _a_decimal(desperdicio_pct, "desperdicio_pct")
    if desp_dec < CERO:
        raise ValueError("El factor de desperdicio no puede ser negativo.")
    if desp_dec > Decimal("100.0"):
        raise ValueError("El factor de desperdicio no puede superar el 100%.")

    # Normalizar porcentaje de desperdicio: si se pasa ej. 5 ó 10, convertir a 0.05 ó 0.10
    if desp_dec >= Decimal("1.0"):
        factor_desperdicio = desp_dec / Decimal("100")
        porcentaje_mostrado = float(desp_dec)
    else:
        factor_desperdicio = desp_dec
        porcentaje_mostrado = float(desp_dec * Decimal("100"))

    # MODO 1: MODO PARAMÉTRICO POR TIPO DE OBRA
    if tipo_obra:
        tipo_obra_norm = str(tipo_obra).strip().lower()
        if tipo_obra_norm == "por_etapa":
            matriz_obra = MATRIZ_RENDIMIENTOS["vivienda"]
        elif tipo_obra_norm in MATRIZ_RENDIMIENTOS:
            matriz_obra = MATRIZ_RENDIMIENTOS[tipo_obra_norm]
        else:
            raise ValueError(
                f"Tipo de obra '{tipo_obra}' no válido. Opciones: vivienda, bodega_industrial, edificio, remodelacion, por_etapa."
            )

        nivel_norm = str(nivel_acabado or "completo").strip().lower()
        if nivel_norm not in ("obra_gris", "estandar", "completo"):
            nivel_norm = "completo"

        etapas_activas = list(matriz_obra.keys())
        if categoria and str(categoria).strip():
            cat_norm = str(categoria).strip().lower()
            filtradas = [e for e in etapas_activas if cat_norm in e.lower() or e.lower() in cat_norm]
            if filtradas:
                etapas_activas = filtradas

        # Si el nivel es obra_gris, omitir la etapa de Acabados
        if nivel_norm == "obra_gris" and "Acabados" in etapas_activas:
            etapas_activas = [e for e in etapas_activas if e != "Acabados"]

        desglose_materiales = []
        etapas_resultado = []
        subtotales_etapa = {}
        monto_total_acumulado = Decimal("0.00")

        # Cargar todos los materiales de la BD en caché por nombre normalizado
        materiales_bd = {m.nombre.strip().lower(): m for m in Material.query.all()}

        for etapa_nombre in etapas_activas:
            items_etapa = matriz_obra.get(etapa_nombre, [])
            items_resultado_etapa = []
            subtotal_etapa = Decimal("0.00")

            for nombre_mat, coef in items_etapa:
                # Filtro por nivel de acabado:
                if nivel_norm == "obra_gris":
                    if "tomacorriente" in nombre_mat.lower():
                        continue
                elif nivel_norm == "estandar":
                    if "cielo raso" in nombre_mat.lower():
                        continue

                # Buscar en catálogo base
                mat = materiales_bd.get(nombre_mat.strip().lower())
                if not mat:
                    for nom_key, m_obj in materiales_bd.items():
                        if nom_key in nombre_mat.lower() or nombre_mat.lower() in nom_key:
                            mat = m_obj
                            break

                id_material = mat.id_material if mat else None
                unidad_medida = mat.unidad_medida if mat else "UND"

                # Determinar precio vigente (menor entre base e historial si existe)
                precio_vigente = Decimal("0.00")
                if mat and mat.precio_material is not None:
                    precio_vigente = _a_decimal(mat.precio_material, f"precio de {nombre_mat}")
                    if getattr(mat, "materiales_proveedores", None):
                        for prov in mat.materiales_proveedores:
                            for hist in (getattr(prov, "historial_precios", None) or []):
                                if hist.precio and Decimal(str(hist.precio)) > CERO:
                                    p_h = Decimal(str(hist.precio))
                                    if precio_vigente == CERO or p_h < precio_vigente:
                                        precio_vigente = p_h

                coef_dec = Decimal(str(coef))
                cantidad_base = area_dec * coef_dec
                cantidad_con_desp = cantidad_base * (Decimal("1") + factor_desperdicio)

                unidad_norm = unidad_medida.strip().upper()
                if unidad_norm in UNIDADES_DISCRETAS:
                    cantidad_sugerida = Decimal(str(math.ceil(float(cantidad_con_desp))))
                else:
                    cantidad_sugerida = cantidad_con_desp.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

                subtotal_item = (cantidad_sugerida * precio_vigente).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
                subtotal_etapa += subtotal_item
                monto_total_acumulado += subtotal_item

                item_dict = {
                    "id_material": id_material,
                    "nombre": mat.nombre if mat else nombre_mat,
                    "etapa": etapa_nombre,
                    "unidad_medida": unidad_medida,
                    "rendimiento_por_m2": float(coef_dec),
                    "cantidad_base": float(cantidad_base.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
                    "cantidad_con_desperdicio": float(cantidad_con_desp.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)),
                    "cantidad_sugerida": float(cantidad_sugerida),
                    "precio_unitario": float(precio_vigente),
                    "subtotal": float(subtotal_item)
                }
                items_resultado_etapa.append(item_dict)
                desglose_materiales.append(item_dict)

            if items_resultado_etapa:
                subtotales_etapa[etapa_nombre] = float(subtotal_etapa)
                etapas_resultado.append({
                    "nombre": etapa_nombre,
                    "subtotal": float(subtotal_etapa),
                    "materiales": items_resultado_etapa
                })

        return {
            "tipo_obra": tipo_obra_norm,
            "nivel_acabado": nivel_norm,
            "area_m2": float(area_dec),
            "porcentaje_desperdicio": porcentaje_mostrado,
            "factor_desperdicio": float(factor_desperdicio),
            "total_estimado": float(monto_total_acumulado),
            "subtotales_etapa": subtotales_etapa,
            "etapas": etapas_resultado,
            "materiales": desglose_materiales
        }

    # MODO 2: MODO PLANTILLA (LEGACY)
    if not id_plantilla:
        raise ValueError("Debe especificar una plantilla base (id_plantilla) o un tipo de obra (tipo_obra).")

    try:
        plantilla_id = int(id_plantilla)
    except (ValueError, TypeError):
        raise ValueError("El identificador de la plantilla debe ser un número entero.")

    plantilla = db.session.get(Plantilla, plantilla_id)
    if not plantilla:
        raise ValueError(f"La plantilla con ID {plantilla_id} no fue encontrada en el sistema.")

    if not plantilla.detalles or len(plantilla.detalles) == 0:
        raise ValueError(f"La plantilla '{plantilla.nombre}' no tiene materiales asociados para realizar el cálculo.")

    desglose_materiales = []
    monto_total_acumulado = Decimal("0.00")

    for det in plantilla.detalles:
        mat = det.material
        if not mat:
            raise ValueError(f"No se encontró el material con ID {det.id_material} asociado a la plantilla.")

        # Rendimiento unitario por m² definido en la plantilla
        rendimiento_unitario = _a_decimal(det.cantidad, f"rendimiento de {mat.nombre}")
        if rendimiento_unitario <= CERO:
            raise ValueError(f"El rendimiento unitario para el material '{mat.nombre}' debe ser mayor a cero.")

        # Validar precio actual del material
        precio_actual = mat.precio_material
        if precio_actual is None:
            raise ValueError(
                f"El material '{mat.nombre}' no tiene ningún precio configurado en el catálogo."
            )

        precio_dec = _a_decimal(precio_actual, f"precio de {mat.nombre}")
        if precio_dec <= CERO:
            raise ValueError(
                f"El material '{mat.nombre}' no tiene un precio unitario configurado o válido (COP ${precio_dec})."
            )

        # Cantidad base = área * rendimiento por m²
        cantidad_base = area_dec * rendimiento_unitario

        # Cantidad con desperdicio aplicado
        cantidad_con_desp = cantidad_base * (Decimal("1") + factor_desperdicio)

        # Redondeo: unidades enteras hacia arriba (ceil) para empaques/unidades discretas,
        # o 2 decimales para unidades continuas (m3, m2, etc.)
        unidad_norm = (mat.unidad_medida or "").strip().upper()
        if unidad_norm in UNIDADES_DISCRETAS:
            cantidad_sugerida = Decimal(str(math.ceil(float(cantidad_con_desp))))
        else:
            cantidad_sugerida = cantidad_con_desp.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

        subtotal = (cantidad_sugerida * precio_dec).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
        monto_total_acumulado += subtotal

        desglose_materiales.append({
            "id_material": mat.id_material,
            "nombre": mat.nombre,
            "unidad_medida": mat.unidad_medida,
            "rendimiento_por_m2": float(rendimiento_unitario),
            "cantidad_base": float(cantidad_base.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
            "cantidad_con_desperdicio": float(cantidad_con_desp.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)),
            "cantidad_sugerida": float(cantidad_sugerida),
            "precio_unitario": float(precio_dec),
            "subtotal": float(subtotal)
        })

    return {
        "id_plantilla": plantilla.id_plantilla,
        "nombre_plantilla": plantilla.nombre,
        "descripcion_plantilla": plantilla.descripcion,
        "area_m2": float(area_dec),
        "porcentaje_desperdicio": porcentaje_mostrado,
        "factor_desperdicio": float(factor_desperdicio),
        "total_estimado": float(monto_total_acumulado),
        "materiales": desglose_materiales
    }


def guardar_presupuesto_calculado(id_proyecto, categoria, items_materiales, estado="borrador"):
    """
    Crea un presupuesto y sus partidas/detalles en la base de datos de manera atómica con rollback garantizado.
    """
    try:
        id_proy = int(id_proyecto)
    except (ValueError, TypeError):
        raise ValueError("El identificador del proyecto debe ser un número entero.")

    proyecto = db.session.get(Proyecto, id_proy)
    if not proyecto:
        raise ValueError(f"El proyecto con ID {id_proy} no existe.")

    if not categoria or not str(categoria).strip():
        categoria = "Presupuesto Calculado por m²"
    categoria = str(categoria).strip()

    if not items_materiales or not isinstance(items_materiales, list) or len(items_materiales) == 0:
        raise ValueError("Debe incluir al menos un material calculado para crear el presupuesto.")

    monto_total = Decimal("0.00")
    detalles_a_crear = []
    materiales_vistos = set()

    try:
        for item in items_materiales:
            if not isinstance(item, dict):
                raise ValueError("Cada material calculado debe ser un objeto válido.")

            id_mat_raw = item.get("id_material")
            if not id_mat_raw:
                raise ValueError("Identificador de material ausente en el cálculo.")

            id_mat = int(id_mat_raw)
            if id_mat in materiales_vistos:
                raise ValueError(f"Material duplicado detectado con ID {id_mat}. Cada partida debe ser única.")
            materiales_vistos.add(id_mat)

            mat = db.session.get(Material, id_mat)
            if not mat:
                raise ValueError(f"El material con ID {id_mat} no existe.")

            cant = _a_decimal(item.get("cantidad") or item.get("cantidad_sugerida"), "cantidad").quantize(
                DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            if cant <= CERO:
                raise ValueError(f"La cantidad para el material '{mat.nombre}' debe ser mayor a cero.")

            prec = _a_decimal(item.get("precio_unitario") or mat.precio_material, "precio_unitario").quantize(
                DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            if prec < CERO:
                raise ValueError(f"El precio unitario para '{mat.nombre}' no puede ser negativo.")

            subtotal = (cant * prec).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
            monto_total += subtotal

            detalles_a_crear.append({
                "id_material": id_mat,
                "cantidad": cant,
                "precio_unitario": prec,
                "subtotal": subtotal,
                "proveedor": str(item.get("proveedor"))[:100] if item.get("proveedor") else "Catálogo Base",
                "url_referencia": str(item.get("url_referencia"))[:500] if item.get("url_referencia") else None
            })

        presupuesto = Presupuesto(
            id_proyecto=id_proy,
            categoria=categoria,
            monto_total=monto_total,
            estado=estado
        )

        db.session.add(presupuesto)
        db.session.flush()

        for d in detalles_a_crear:
            det = DetallePresupuesto(
                id_presupuesto=presupuesto.id_presupuesto,
                id_material=d["id_material"],
                cantidad=d["cantidad"],
                precio_unitario=d["precio_unitario"],
                subtotal=d["subtotal"],
                proveedor=d["proveedor"],
                url_referencia=d["url_referencia"]
            )
            db.session.add(det)

        db.session.commit()
        return presupuesto
    except ValueError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error inesperado al persistir presupuesto calculado: {str(exc)}") from exc
