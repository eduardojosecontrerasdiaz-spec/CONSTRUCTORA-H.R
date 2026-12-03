import unittest
import os
import secrets
from unittest.mock import patch
from app import validar_secret_key_produccion, create_app


class TestCorreccionSecretKey(unittest.TestCase):
    """
    Pruebas técnicas para la validación definitiva de SECRET_KEY en producción:
    1. Una clave vacía sea rechazada.
    2. Una clave de ejemplo publicada sea rechazada.
    3. Una clave repetida sea rechazada.
    4. Una clave secuencial sea rechazada.
    5. Una clave válida generada criptográficamente sea aceptada.
    """

    def test_1_rechazo_clave_vacia_o_nula(self):
        """1. Una clave vacía, nula o de solo espacios debe ser rechazada."""
        claves_vacias = [None, "", "    ", "\t\n"]
        for c in claves_vacias:
            with self.subTest(clave=c):
                with self.assertRaises(RuntimeError) as ctx:
                    validar_secret_key_produccion(c)
                self.assertIn("definir secret_key", str(ctx.exception).lower())

    def test_2_rechazo_claves_de_ejemplo_publicadas(self):
        """2. Claves de ejemplo publicadas en la documentación o repositorios deben ser rechazadas."""
        claves_publicadas = [
            "clave_secreta_super_segura_de_produccion_con_minimo_32_caracteres",
            "constructora_hr_secret_key_2026_produccion_segura_32char",
            "super_secret_key_for_security_test_suite_2026",
            "a_very_secure_and_long_secret_key_for_v2_suite_2026",
            "default_secret_key_constructora_hr_2026_segura",
            "clave_de_ejemplo_publicada_en_documentacion_2026"
        ]
        for c in claves_publicadas:
            with self.subTest(clave=c):
                with self.assertRaises(RuntimeError) as ctx:
                    validar_secret_key_produccion(c)
                self.assertTrue(
                    "publicada" in str(ctx.exception).lower() or
                    "débil" in str(ctx.exception).lower() or
                    "predeterminada" in str(ctx.exception).lower()
                )

    def test_3_rechazo_claves_repetidas_y_baja_entropia(self):
        """3. Cadenas repetidas o patrones de baja diversidad de caracteres deben ser rechazadas."""
        claves_repetidas = [
            "a" * 64,                                         # 1 caracter repetido
            "1234567890" * 4,                                 # Patrón de bloque repetido
            "ababababababababababababababababababababababab",  # 2 caracteres repetidos
            "constructora123constructora123constructora123"   # Bloque repetido
        ]
        for c in claves_repetidas:
            with self.subTest(clave=c):
                with self.assertRaises(RuntimeError) as ctx:
                    validar_secret_key_produccion(c)
                self.assertTrue(
                    "repetidos" in str(ctx.exception).lower() or
                    "entropía" in str(ctx.exception).lower()
                )

    def test_4_rechazo_claves_secuenciales(self):
        """4. Cadenas secuenciales (alfabéticas o numéricas ordenadas) deben ser rechazadas."""
        claves_secuenciales = [
            "abcdefghijklmnopqrstuvwxyz012345",              # Secuencia alfabética ascendente
            "01234567890123456789012345678901",              # Secuencia numérica
            "zyxwvutsrqponmlkjihgfedcba0987654321",          # Secuencia descendente
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"               # Secuencia mayúsculas
        ]
        for c in claves_secuenciales:
            with self.subTest(clave=c):
                with self.assertRaises(RuntimeError) as ctx:
                    validar_secret_key_produccion(c)
                self.assertTrue(
                    "secuencias" in str(ctx.exception).lower() or
                    "entropía" in str(ctx.exception).lower()
                )

    def test_5_aceptacion_clave_valida_generada_criptograficamente(self):
        """5. Una clave válida generada criptográficamente (secrets.token_urlsafe(48)) debe ser aceptada."""
        claves_validas = [
            secrets.token_urlsafe(48),  # Generador recomendado oficial
            secrets.token_hex(32),      # Hexadecimal de 64 caracteres
            secrets.token_urlsafe(64),
            "8f4a1c3e9b2d7f0a5e8c1b4d7a0e3f6b9c2e5a8d1f4b7c0e3a6d9f2b5c8e1a4d",
            "cK9#m$P2!wZ8*qL5^vR1@tY4&nB7%xS3!eD6(jF0)hM9~gQ2?vK8+bW3"
        ]
        for c in claves_validas:
            with self.subTest(clave=c):
                try:
                    resultado = validar_secret_key_produccion(c)
                    self.assertTrue(resultado)
                except Exception as err:
                    self.fail(f"La clave criptográfica válida fue rechazada erróneamente: {err}")

    def test_rechazo_marcadores_de_posicion(self):
        """Rechaza explícitamente marcadores de posición como los sugeridos en plantillas .env."""
        marcadores = [
            "<GENERAR_CLAVE_ALEATORIA_HEX_64_CARACTERES>",
            "<GENERAR_CON_PYTHON_SECRETS_TOKEN_URLSAFE_48>",
            "<CAMBIAR_EN_PRODUCCION_POR_CADENA_ALEATORIA>",
            "PONER_AQUI_SECRET_KEY_ALEATORIA_64",
            "<INSERT_YOUR_SECRET_KEY_HERE_MIN_32_CHARS>"
        ]
        for m in marcadores:
            with self.subTest(marcador=m):
                with self.assertRaises((RuntimeError, ValueError)) as ctx:
                    validar_secret_key_produccion(m)
                self.assertIn("marcador de posición", str(ctx.exception).lower())

    def test_rechazo_claves_menores_a_32_caracteres(self):
        """Rechaza cualquier clave con longitud estrictamente menor a 32 caracteres."""
        claves_cortas = [
            "clave_corta",
            "1234567890123456789012345678901",  # 31 caracteres
            "abc!#123",
            "token_31_caracteres_invalido__"
        ]
        for c in claves_cortas:
            with self.subTest(clave=c):
                with self.assertRaises((RuntimeError, ValueError)) as ctx:
                    validar_secret_key_produccion(c)
                self.assertIn("32 caracteres", str(ctx.exception).lower())

    def test_arranque_produccion_falla_con_secret_key_invalida(self):
        """El arranque normal create_app() lanza RuntimeError si SECRET_KEY es insegura en producción."""
        with patch.dict(os.environ, {"SECRET_KEY": "<GENERAR_CLAVE_ALEATORIA_HEX_64_CARACTERES>", "FLASK_ENV": "production"}):
            with self.assertRaises((RuntimeError, ValueError)):
                create_app()


if __name__ == "__main__":
    unittest.main()
