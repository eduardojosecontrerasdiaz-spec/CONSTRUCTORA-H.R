"""
Servicio para la generación formal de documentos en formato PDF 1.4 nativo.
No requiere dependencias externas (100% Python puro).
Genera PDFs válidos compatibles con visores estándar (Adobe, Chrome, Edge, etc.).
"""

from decimal import Decimal


def _sanear_texto(texto):
    """Limpia caracteres especiales y acentos para compatibilidad con codificación Latin-1/PDFDocEncoding."""
    if texto is None:
        return ""
    reemplazos = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U",
        "ñ": "n", "Ñ": "N", "¿": "", "¡": "", "º": "o", "ª": "a",
        "–": "-", "—": "-", """: '"', """: '"', "'": "'", "'": "'",
        "²": "2", "³": "3", "€": "EUR", "$": "$",
    }
    s = str(texto)
    for orig, rep in reemplazos.items():
        s = s.replace(orig, rep)
    # Reemplazar cualquier caracter no-latin1
    return s.encode("latin-1", "replace").decode("latin-1")


def _escapar_pdf_string(texto):
    """Escapa paréntesis y diagonales inversas para cadenas literales PDF (text)."""
    t = _sanear_texto(texto)
    return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class CanvasPDF:
    """Constructor de páginas PDF 1.4 en memoria."""

    def __init__(self, ancho=612, alto=792):
        self.ancho = ancho
        self.alto = alto
        self.comandos = []

    def set_fill_color(self, r, g, b):
        self.comandos.append(f"{r:.3f} {g:.3f} {b:.3f} rg")

    def set_stroke_color(self, r, g, b):
        self.comandos.append(f"{r:.3f} {g:.3f} {b:.3f} RG")

    def set_line_width(self, w):
        self.comandos.append(f"{w:.2f} w")

    def rect(self, x, y, w, h, fill=True, stroke=False):
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        self.comandos.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re {op}")

    def line(self, x1, y1, x2, y2):
        self.comandos.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    def text(self, x, y, texto, fuente="/F2", tamano=10):
        t_esc = _escapar_pdf_string(texto)
        self.comandos.append("BT")
        self.comandos.append(f"{fuente} {tamano} Tf")
        self.comandos.append(f"{x:.2f} {y:.2f} Td")
        self.comandos.append(f"({t_esc}) Tj")
        self.comandos.append("ET")

    def get_stream_bytes(self):
        stream_content = "\n".join(self.comandos) + "\n"
        return stream_content.encode("latin-1")


class DocumentoPDF:
    """Ensambla un documento PDF 1.4 con varias páginas."""

    def __init__(self, ancho=612, alto=792):
        self.ancho = ancho
        self.alto = alto
        self.paginas = []

    def nueva_pagina(self):
        p = CanvasPDF(self.ancho, self.alto)
        self.paginas.append(p)
        return p

    def compilar(self):
        if not self.paginas:
            self.nueva_pagina()

        num_paginas = len(self.paginas)
        # Objeto 1: Catalog
        # Objeto 2: Pages
        # Objeto 3..(3 + num_paginas - 1): Page objects
        # Objeto fuente F1 (Helvetica-Bold): 3 + num_paginas
        # Objeto fuente F2 (Helvetica): 4 + num_paginas
        # Objetos de contenido de cada página: (5 + num_paginas) a (5 + 2*num_paginas - 1)

        id_catalog = 1
        id_pages = 2
        ids_page = [3 + i for i in range(num_paginas)]
        id_font_bold = 3 + num_paginas
        id_font_regular = 4 + num_paginas
        ids_contents = [5 + num_paginas + i for i in range(num_paginas)]

        total_objetos = 4 + 2 * num_paginas

        offsets = {}
        pdf_bytes = bytearray()
        pdf_bytes.extend(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

        def escribir_objeto(obj_id, contenido_bytes):
            offsets[obj_id] = len(pdf_bytes)
            pdf_bytes.extend(f"{obj_id} 0 obj\n".encode("latin-1"))
            pdf_bytes.extend(contenido_bytes)
            pdf_bytes.extend(b"\nendobj\n")

        # 1. Catalog
        escribir_objeto(id_catalog, f"<< /Type /Catalog /Pages {id_pages} 0 R >>".encode("latin-1"))

        # 2. Pages
        kids_str = " ".join(f"{id_p} 0 R" for id_p in ids_page)
        escribir_objeto(id_pages, f"<< /Type /Pages /Kids [{kids_str}] /Count {num_paginas} >>".encode("latin-1"))

        # 3. Fuentes
        escribir_objeto(id_font_bold, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        escribir_objeto(id_font_regular, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")

        # 4. Objetos Page y Contents
        for i, pagina in enumerate(self.paginas):
            id_p = ids_page[i]
            id_c = ids_contents[i]
            stream_bytes = pagina.get_stream_bytes()

            page_dict = (
                f"<< /Type /Page /Parent {id_pages} 0 R "
                f"/MediaBox [0 0 {self.ancho} {self.alto}] "
                f"/Resources << /Font << /F1 {id_font_bold} 0 R /F2 {id_font_regular} 0 R >> >> "
                f"/Contents {id_c} 0 R >>"
            ).encode("latin-1")
            escribir_objeto(id_p, page_dict)

            content_dict = f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1") + stream_bytes + b"endstream"
            escribir_objeto(id_c, content_dict)

        # XREF
        startxref = len(pdf_bytes)
        pdf_bytes.extend(f"xref\n0 {total_objetos + 1}\n".encode("latin-1"))
        pdf_bytes.extend(b"0000000000 65535 f \n")
        for obj_id in range(1, total_objetos + 1):
            offset = offsets.get(obj_id, 0)
            pdf_bytes.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))

        # Trailer
        trailer = (
            f"trailer\n<< /Size {total_objetos + 1} /Root {id_catalog} 0 R >>\n"
            f"startxref\n{startxref}\n%%EOF\n"
        ).encode("latin-1")
        pdf_bytes.extend(trailer)

        return bytes(pdf_bytes)


def generar_pdf_presupuesto(presupuesto):
    """
    Genera un archivo PDF formal de alta calidad para un Presupuesto dado.
    Incluye encabezado de la empresa, datos del cliente y proyecto, tabla de partidas y resumen monetario.
    """
    doc = DocumentoPDF()
    p = doc.nueva_pagina()

    # 1. Franja superior institucional
    p.set_fill_color(0.12, 0.23, 0.38)  # Azul oscuro institucional
    p.rect(0, 740, 612, 52, fill=True, stroke=False)

    p.set_fill_color(1.0, 1.0, 1.0)
    p.text(40, 760, "CONSTRUCTORA-H.R", fuente="/F1", tamano=18)
    p.text(40, 747, "Construindustrias H.R. S.A.S. - Presupuestos y Cotizaciones", fuente="/F2", tamano=9)

    # 2. Título y estado del documento
    p.set_fill_color(0.15, 0.15, 0.15)
    p.text(40, 710, f"PRESUPUESTO #{presupuesto.id_presupuesto}", fuente="/F1", tamano=16)

    estado = (presupuesto.estado or "borrador").upper()
    color_estado = (0.2, 0.6, 0.2) if estado == "APROBADO" else ((0.8, 0.2, 0.2) if estado == "RECHAZADO" else (0.4, 0.4, 0.4))
    p.set_fill_color(*color_estado)
    p.text(450, 710, f"ESTADO: {estado}", fuente="/F1", tamano=12)

    # Línea separadora
    p.set_stroke_color(0.8, 0.8, 0.8)
    p.set_line_width(1.0)
    p.line(40, 700, 572, 700)

    # 3. Cuadro de Metadatos (Proyecto y Cliente)
    p.set_fill_color(0.96, 0.97, 0.98)
    p.rect(40, 620, 532, 70, fill=True, stroke=False)

    p.set_fill_color(0.2, 0.2, 0.2)
    # Columna izquierda: Proyecto
    nombre_proy = presupuesto.proyecto.nombre if presupuesto.proyecto else "No asignado"
    ubicacion = presupuesto.proyecto.ubicacion if (presupuesto.proyecto and presupuesto.proyecto.ubicacion) else "N/D"
    area = f"{presupuesto.proyecto.area_m2} m2" if (presupuesto.proyecto and presupuesto.proyecto.area_m2) else "N/D"

    p.text(50, 672, f"Proyecto: {nombre_proy}", fuente="/F1", tamano=10)
    p.text(50, 656, f"Ubicacion: {ubicacion}", fuente="/F2", tamano=9)
    p.text(50, 640, f"Area de Trabajo: {area}", fuente="/F2", tamano=9)
    p.text(50, 626, f"Categoria: {presupuesto.categoria or 'General'}", fuente="/F2", tamano=9)

    # Columna derecha: Cliente y Fecha
    cliente_nombre = "N/D"
    cliente_doc = "N/D"
    if presupuesto.proyecto and presupuesto.proyecto.cliente_relacion:
        c = presupuesto.proyecto.cliente_relacion
        cliente_nombre = c.nombre.strip() if c.nombre else "N/D"
        cliente_doc = f"{c.tipo_documento or 'DOC'}: {c.numero_documento or 'N/D'}"
    elif presupuesto.proyecto and presupuesto.proyecto.cliente:
        cliente_nombre = presupuesto.proyecto.cliente

    fecha_str = presupuesto.fecha.strftime("%Y-%m-%d %H:%M") if presupuesto.fecha else "N/D"

    p.text(320, 672, f"Cliente: {cliente_nombre}", fuente="/F1", tamano=10)
    p.text(320, 656, f"Documento: {cliente_doc}", fuente="/F2", tamano=9)
    p.text(320, 640, f"Fecha Emision: {fecha_str}", fuente="/F2", tamano=9)

    # 4. Tabla de Partidas / Materiales
    y = 595
    # Cabecera de tabla
    p.set_fill_color(0.12, 0.23, 0.38)
    p.rect(40, y - 5, 532, 18, fill=True, stroke=False)
    p.set_fill_color(1.0, 1.0, 1.0)
    p.text(45, y, "#", fuente="/F1", tamano=9)
    p.text(70, y, "Material / Descripcion", fuente="/F1", tamano=9)
    p.text(280, y, "Unidad", fuente="/F1", tamano=9)
    p.text(340, y, "Cantidad", fuente="/F1", tamano=9)
    p.text(420, y, "Precio Unit.", fuente="/F1", tamano=9)
    p.text(500, y, "Subtotal", fuente="/F1", tamano=9)

    detalles = presupuesto.detalles or []
    y -= 20

    p.set_fill_color(0.2, 0.2, 0.2)
    for idx, d in enumerate(detalles, 1):
        if y < 100:
            # Nueva página para desbordamiento
            p = doc.nueva_pagina()
            y = 720
            # Cabecera resumida en página siguiente
            p.set_fill_color(0.12, 0.23, 0.38)
            p.rect(40, y - 5, 532, 18, fill=True, stroke=False)
            p.set_fill_color(1.0, 1.0, 1.0)
            p.text(45, y, "#", fuente="/F1", tamano=9)
            p.text(70, y, "Material / Descripcion (cont.)", fuente="/F1", tamano=9)
            p.text(280, y, "Unidad", fuente="/F1", tamano=9)
            p.text(340, y, "Cantidad", fuente="/F1", tamano=9)
            p.text(420, y, "Precio Unit.", fuente="/F1", tamano=9)
            p.text(500, y, "Subtotal", fuente="/F1", tamano=9)
            y -= 20
            p.set_fill_color(0.2, 0.2, 0.2)

        # Fila alterna de fondo
        if idx % 2 == 0:
            p.set_fill_color(0.97, 0.97, 0.97)
            p.rect(40, y - 4, 532, 16, fill=True, stroke=False)
            p.set_fill_color(0.2, 0.2, 0.2)

        mat_nombre = d.material.nombre if d.material else f"Material #{d.id_material}"
        unidad = d.material.unidad_medida if (d.material and d.material.unidad_medida) else "UND"
        cant_str = f"{Decimal(str(d.cantidad)):.2f}"
        precio_str = f"${Decimal(str(d.precio_unitario)):,.2f}"
        subt_str = f"${Decimal(str(d.subtotal)):,.2f}"

        # Truncar nombre largo si excede ancho
        if len(mat_nombre) > 35:
            mat_nombre = mat_nombre[:32] + "..."

        p.text(45, y, str(idx), fuente="/F2", tamano=9)
        p.text(70, y, mat_nombre, fuente="/F2", tamano=9)
        p.text(280, y, unidad, fuente="/F2", tamano=9)
        p.text(340, y, cant_str, fuente="/F2", tamano=9)
        p.text(420, y, precio_str, fuente="/F2", tamano=9)
        p.text(500, y, subt_str, fuente="/F1", tamano=9)

        y -= 16

    # Línea inferior de la tabla
    p.set_stroke_color(0.8, 0.8, 0.8)
    p.line(40, y + 8, 572, y + 8)

    # 5. Cuadro de Totales
    y -= 10
    if y < 80:
        p = doc.nueva_pagina()
        y = 700

    p.set_fill_color(0.94, 0.96, 0.98)
    p.rect(340, y - 35, 232, 40, fill=True, stroke=False)

    p.set_fill_color(0.12, 0.23, 0.38)
    p.text(350, y - 10, "MONTO TOTAL:", fuente="/F1", tamano=11)
    monto_fmt = f"${Decimal(str(presupuesto.monto_total or 0)):,.2f}"
    p.text(440, y - 10, monto_fmt, fuente="/F1", tamano=13)

    if presupuesto.motivo_rechazo:
        y -= 45
        p.set_fill_color(0.8, 0.2, 0.2)
        p.text(40, y, f"Motivo de rechazo: {presupuesto.motivo_rechazo}", fuente="/F1", tamano=9)

    # 6. Pie de página formal en TODAS las páginas con numeración real (Página X de Y)
    total_paginas = len(doc.paginas)
    for idx_pag, pagina in enumerate(doc.paginas, 1):
        pagina.set_stroke_color(0.85, 0.85, 0.85)
        pagina.set_line_width(0.75)
        pagina.line(40, 45, 572, 45)
        pagina.set_fill_color(0.5, 0.5, 0.5)
        pagina.text(40, 32, "CONSTRUCTORA-H.R - Documento oficial generado digitalmente por el sistema.", fuente="/F2", tamano=8)
        pagina.text(480, 32, f"Pagina {idx_pag} de {total_paginas}", fuente="/F2", tamano=8)

    return doc.compilar()


def generar_pdf_reporte_dashboard(datos):
    """
    Genera un informe PDF formal con las estadísticas ejecutivas del dashboard.
    """
    doc = DocumentoPDF()
    p = doc.nueva_pagina()

    # Franja superior
    p.set_fill_color(0.12, 0.23, 0.38)
    p.rect(0, 740, 612, 52, fill=True, stroke=False)
    p.set_fill_color(1.0, 1.0, 1.0)
    p.text(40, 760, "CONSTRUCTORA-H.R", fuente="/F1", tamano=18)
    p.text(40, 747, "Construindustrias H.R. S.A.S. - Informe Ejecutivo de Operaciones", fuente="/F2", tamano=9)

    # Título
    p.set_fill_color(0.15, 0.15, 0.15)
    p.text(40, 705, "REPORTE GENERAL CONSOLIDADO", fuente="/F1", tamano=15)

    p.set_stroke_color(0.8, 0.8, 0.8)
    p.line(40, 695, 572, 695)

    resumen = datos.get("resumen", {})
    # Tarjetas de resumen
    y = 650
    # Tarjeta 1: Proyectos
    p.set_fill_color(0.95, 0.96, 0.98)
    p.rect(40, y - 40, 160, 50, fill=True, stroke=False)
    p.set_fill_color(0.3, 0.3, 0.3)
    p.text(50, y - 5, "PROYECTOS", fuente="/F1", tamano=10)
    p.text(50, y - 25, f"Total: {resumen.get('total_proyectos', 0)} (Activos: {resumen.get('proyectos_activos', 0)})", fuente="/F2", tamano=9)

    # Tarjeta 2: Clientes
    p.set_fill_color(0.95, 0.96, 0.98)
    p.rect(210, y - 40, 160, 50, fill=True, stroke=False)
    p.set_fill_color(0.3, 0.3, 0.3)
    p.text(220, y - 5, "CLIENTES ACTIVOS", fuente="/F1", tamano=10)
    p.text(220, y - 25, f"Total: {resumen.get('total_clientes', 0)}", fuente="/F2", tamano=9)

    # Tarjeta 3: Presupuestado
    p.set_fill_color(0.95, 0.96, 0.98)
    p.rect(380, y - 40, 192, 50, fill=True, stroke=False)
    p.set_fill_color(0.12, 0.23, 0.38)
    p.text(390, y - 5, "TOTAL PRESUPUESTADO", fuente="/F1", tamano=10)
    monto_total = resumen.get('monto_total_presupuestado', 0)
    p.text(390, y - 25, f"${monto_total:,.2f}", fuente="/F1", tamano=11)

    # Tabla de presupuestos recientes
    y = 570
    p.set_fill_color(0.15, 0.15, 0.15)
    p.text(40, y, "Ultimos Presupuestos Registrados", fuente="/F1", tamano=12)

    y -= 15
    p.set_fill_color(0.12, 0.23, 0.38)
    p.rect(40, y - 5, 532, 18, fill=True, stroke=False)
    p.set_fill_color(1.0, 1.0, 1.0)
    p.text(45, y, "ID", fuente="/F1", tamano=9)
    p.text(75, y, "Proyecto", fuente="/F1", tamano=9)
    p.text(260, y, "Categoria", fuente="/F1", tamano=9)
    p.text(380, y, "Estado", fuente="/F1", tamano=9)
    p.text(480, y, "Monto", fuente="/F1", tamano=9)

    pres_recientes = datos.get("presupuestos_recientes", [])
    y -= 20
    for idx, pr in enumerate(pres_recientes, 1):
        if idx % 2 == 0:
            p.set_fill_color(0.97, 0.97, 0.97)
            p.rect(40, y - 4, 532, 16, fill=True, stroke=False)
        p.set_fill_color(0.2, 0.2, 0.2)
        p.text(45, y, str(pr.get("id_presupuesto")), fuente="/F2", tamano=9)
        p.text(75, y, str(pr.get("proyecto_nombre", "N/A"))[:28], fuente="/F2", tamano=9)
        p.text(260, y, str(pr.get("categoria", "General"))[:18], fuente="/F2", tamano=9)
        p.text(380, y, str(pr.get("estado", "borrador")), fuente="/F2", tamano=9)
        p.text(480, y, f"${pr.get('monto_total', 0):,.2f}", fuente="/F1", tamano=9)
        y -= 16

    # Pie de página formal en TODAS las páginas con numeración real (Página X de Y)
    total_paginas = len(doc.paginas)
    for idx_pag, pagina in enumerate(doc.paginas, 1):
        pagina.set_stroke_color(0.85, 0.85, 0.85)
        pagina.set_line_width(0.75)
        pagina.line(40, 45, 572, 45)
        pagina.set_fill_color(0.5, 0.5, 0.5)
        pagina.text(40, 32, "CONSTRUCTORA-H.R - Reporte del Sistema.", fuente="/F2", tamano=8)
        pagina.text(480, 32, f"Pagina {idx_pag} de {total_paginas}", fuente="/F2", tamano=8)

    return doc.compilar()
