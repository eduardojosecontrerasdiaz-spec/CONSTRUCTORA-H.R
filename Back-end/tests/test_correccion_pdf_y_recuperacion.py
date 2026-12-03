import unittest
import io
from datetime import datetime, timezone, timedelta
from pypdf import PdfReader
from app import create_app
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.codigo_recuperacion import CodigoRecuperacion
from app.services.pdf_service import generar_pdf_presupuesto
from app.services.auth_service import (
    solicitar_recuperacion_contrasena,
    verificar_codigo_recuperacion,
    restablecer_contrasena,
    MAX_INTENTOS_RECUPERACION
)
from werkzeug.security import generate_password_hash, check_password_hash


class DummyEntity:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

    def __getattr__(self, name):
        return None


class TestCorreccionPdfYRecuperacion(unittest.TestCase):
    """
    Pruebas técnicas para el Punto 9:
    1. Generación de PDF con cálculo real de páginas (Página X de Y):
       - Pocas partidas (1 página)
       - Muchas partidas (documento multipágina)
       - Nombres y descripciones largas
    2. Seguridad en recuperación de contraseñas:
       - Código protegido con hash en base de datos (nunca texto plano)
       - Expiración de 15 minutos
       - Uso único y rechazo de reutilización
       - Límite de intentos fallidos (máximo 5 intentos)
       - Actualización condicional atómica
    """

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Rol de prueba
        rol = Rol.query.filter_by(nombre="Administrador").first()
        if not rol:
            rol = Rol(nombre="Administrador", descripcion="Admin")
            db.session.add(rol)
            db.session.commit()

        # Usuario para recuperación
        self.correo_user = "usuario.recupera@constructora-hr.com"
        self.usuario = Usuario(
            nombre="Alvaro",
            apellido="Uribe",
            correo=self.correo_user,
            contrasena=generate_password_hash("ClaveAnterior123!#"),
            id_rol=rol.id_rol,
            estado=True
        )
        db.session.add(self.usuario)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # --- PRUEBAS DE PDF ---

    def _crear_datos_presupuesto(self, num_partidas=3, nombre_largo=False):
        proyecto = DummyEntity(
            id_proyecto=101,
            nombre="Centro Comercial Gran Plaza" if not nombre_largo else "Mega Proyecto Urbanístico y Comercial Residencial del Norte de Bogotá D.C. Fase IV",
            ubicacion="Calle 100 # 15-20, Bogotá",
            descripcion="Construcción comercial de alta escala",
            area_m2=150.0,
            cliente="Inversiones Gran Plaza S.A.S."
        )
        cliente = DummyEntity(
            id_cliente=201,
            nombre="Inversiones Gran Plaza S.A.S.",
            numero_documento="900.876.543-1",
            telefono="3001234567",
            correo="gerencia@granplaza.com"
        )
        presupuesto = DummyEntity(
            id_presupuesto=501,
            total=num_partidas * 150000.0,
            fecha_creacion=datetime.now(timezone.utc),
            estado="aprobado"
        )
        detalles = []
        for i in range(1, num_partidas + 1):
            desc = f"Partida {i}: Excavación y replanteo con maquinaria pesada"
            if nombre_largo:
                desc += " incluyendo retiro de escombros, transporte a botadero autorizado, compactación del terreno y pruebas de densidad con densímetro nuclear."
            mat = DummyEntity(nombre=desc, unidad_medida="m3")
            detalles.append(DummyEntity(
                id_detalle_presupuesto=i,
                id_material=i,
                material=mat,
                cantidad=10.0 * i,
                precio_unitario=15000.0,
                subtotal=150000.0 * i
            ))
        presupuesto.proyecto = proyecto
        presupuesto.detalles = detalles
        return presupuesto

    def test_pdf_pocas_partidas_pagina_1_de_1(self):
        """PDF con pocas partidas genera exactamente 1 página con numeración 'Página 1 de 1'."""
        pres = self._crear_datos_presupuesto(num_partidas=3)
        pdf_bytes = generar_pdf_presupuesto(pres)
        self.assertIsNotNone(pdf_bytes)
        self.assertGreater(len(pdf_bytes), 1000)

        reader = PdfReader(io.BytesIO(pdf_bytes))
        self.assertEqual(len(reader.pages), 1)
        texto = reader.pages[0].extract_text()
        self.assertTrue("Pagina 1 de 1" in texto or "Página 1 de 1" in texto)

    def test_pdf_muchas_partidas_multipagina_numeracion_consecutiva(self):
        """PDF con 35 partidas genera múltiples páginas y cada página muestra 'Página X de Y' correcto."""
        pres = self._crear_datos_presupuesto(num_partidas=35, nombre_largo=True)
        pdf_bytes = generar_pdf_presupuesto(pres)
        self.assertIsNotNone(pdf_bytes)

        reader = PdfReader(io.BytesIO(pdf_bytes))
        num_paginas = len(reader.pages)
        self.assertGreater(num_paginas, 1, "Debe ser un documento multipágina")

        for idx, page in enumerate(reader.pages):
            texto = page.extract_text()
            pie_1 = f"Pagina {idx + 1} de {num_paginas}"
            pie_2 = f"Página {idx + 1} de {num_paginas}"
            self.assertTrue(pie_1 in texto or pie_2 in texto, f"El pie '{pie_1}' debe aparecer en la página {idx + 1}")

    # --- PRUEBAS DE RECUPERACIÓN DE CONTRASEÑA ---

    def test_recuperacion_codigo_almacenado_como_hash_nunca_texto_plano(self):
        """El código de recuperación se almacena exclusivamente en hash, nunca en texto plano."""
        res = solicitar_recuperacion_contrasena(self.correo_user)
        self.assertTrue(res["solicitado"])
        codigo_plano = res["codigo_dev"]
        self.assertIsNotNone(codigo_plano)
        self.assertEqual(len(codigo_plano), 6)

        # Consultar la fila en base de datos
        registro = CodigoRecuperacion.query.filter_by(id_usuario=self.usuario.id_usuario, utilizado=False).first()
        self.assertIsNotNone(registro)
        # La columna codigo NO debe ser igual al código en texto plano
        self.assertNotEqual(registro.codigo, codigo_plano)
        # Debe ser un hash válido verificable con check_password_hash
        self.assertTrue(check_password_hash(registro.codigo, codigo_plano))

    def test_recuperacion_expiracion_15_minutos(self):
        """Un código con más de 15 minutos queda automáticamente expirado e invalidado."""
        res = solicitar_recuperacion_contrasena(self.correo_user)
        codigo_plano = res["codigo_dev"]

        registro = CodigoRecuperacion.query.filter_by(id_usuario=self.usuario.id_usuario, utilizado=False).first()
        # Simular que transcurrieron 16 minutos
        registro.fecha_expiracion = datetime.now(timezone.utc) - timedelta(minutes=16)
        db.session.commit()

        with self.assertRaises(ValueError) as ctx:
            verificar_codigo_recuperacion(self.correo_user, codigo_plano)
        self.assertIn("expirado", str(ctx.exception).lower())

    def test_recuperacion_bloqueo_por_maximos_intentos_fallidos(self):
        """Tras 5 intentos fallidos consecutivos, el código se bloquea y se marca como utilizado."""
        res = solicitar_recuperacion_contrasena(self.correo_user)

        # Probar 5 veces con código erróneo
        for intento in range(MAX_INTENTOS_RECUPERACION):
            with self.assertRaises(ValueError):
                verificar_codigo_recuperacion(self.correo_user, "000000")

        # El 6to intento o usar el código real ahora debe fallar porque quedó invalidado
        registro = CodigoRecuperacion.query.filter_by(id_usuario=self.usuario.id_usuario).order_by(CodigoRecuperacion.id_codigo.desc()).first()
        self.assertTrue(registro.utilizado, "El registro debe quedar marcado como utilizado tras agotar intentos.")
        self.assertGreaterEqual(registro.intentos_fallidos, MAX_INTENTOS_RECUPERACION)

    def test_recuperacion_uso_unico_y_actualizacion_atomica(self):
        """Un código solo puede utilizarse una vez; el segundo intento de restablecimiento falla."""
        res = solicitar_recuperacion_contrasena(self.correo_user)
        codigo_plano = res["codigo_dev"]

        # Primer restablecimiento exitoso
        nueva_clave = "NuevaClaveValida2026!#"
        res_reset = restablecer_contrasena(self.correo_user, codigo_plano, nueva_clave)
        self.assertIn("restablecida", res_reset["mensaje"].lower())

        # Verificar cambio de clave en usuario
        db.session.refresh(self.usuario)
        self.assertTrue(check_password_hash(self.usuario.contrasena, nueva_clave))

        # Reintento con el mismo código debe fallar por uso único
        with self.assertRaises(ValueError) as ctx:
            restablecer_contrasena(self.correo_user, codigo_plano, "OtraClaveMas2026!")
        self.assertIn("utilizado", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
