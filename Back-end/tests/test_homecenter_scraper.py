import unittest
from unittest.mock import patch, MagicMock
from decimal import Decimal
import json
import sys

# Si playwright no está instalado en el entorno local, registrar módulo mock en sys.modules
if "playwright" not in sys.modules:
    mock_playwright_module = MagicMock()
    mock_sync_api_module = MagicMock()
    mock_playwright_module.sync_api = mock_sync_api_module
    sys.modules["playwright"] = mock_playwright_module
    sys.modules["playwright.sync_api"] = mock_sync_api_module

from app.scrapers.homecenter_scraper import HomecenterScraper
from app.scrapers.base_scraper import (
    ScraperValidationError,
    ScraperInvalidResponseError,
    ScraperConnectionError,
)


class TestHomecenterScraper(unittest.TestCase):
    def setUp(self):
        self.scraper = HomecenterScraper(timeout=10)

    def test_init_and_validation(self):
        self.assertEqual(self.scraper.proveedor_nombre, "homecenter_colombia")
        self.assertEqual(self.scraper.timeout, 10.0)

        with self.assertRaises(ScraperValidationError):
            self.scraper.search("")

        with self.assertRaises(ScraperValidationError):
            self.scraper.search("cemento", from_index=-1)

        with self.assertRaises(ScraperValidationError):
            self.scraper.search("cemento", from_index=10, to_index=5)

    def test_convertir_decimal(self):
        self.assertEqual(self.scraper._convertir_decimal("32500"), Decimal("32500.00"))
        self.assertEqual(self.scraper._convertir_decimal("32.500"), Decimal("32500.00"))
        self.assertEqual(self.scraper._convertir_decimal("$ 32.500 COP"), Decimal("32500.00"))
        self.assertEqual(self.scraper._convertir_decimal(32500), Decimal("32500.00"))
        self.assertIsNone(self.scraper._convertir_decimal(None))
        self.assertIsNone(self.scraper._convertir_decimal("invalido"))
        self.assertIsNone(self.scraper._convertir_decimal(-500))

    @patch("playwright.sync_api.sync_playwright")
    def test_search_successful_normalization(self, mock_playwright):
        sample_next_data = {
            "props": {
                "pageProps": {
                    "searchProps": {
                        "searchData": {
                            "results": [
                                {
                                    "skuId": "13846",
                                    "displayName": "Cemento Argos Gris 50kg",
                                    "brand": "Argos",
                                    "url": "/homecenter-co/product/13846",
                                    "stock": 45,
                                    "prices": [
                                        {
                                            "type": "NORMAL",
                                            "price": "32.500",
                                            "priceWithoutFormatting": 32500
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_page = MagicMock()
        mock_page.evaluate.return_value = json.dumps(sample_next_data)
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1
        mock_page.locator.return_value = mock_locator
        mock_locator.first = mock_locator

        mock_context = MagicMock()
        mock_context.new_page.return_value = mock_page

        mock_browser = MagicMock()
        mock_browser.new_context.return_value = mock_context

        mock_p_instance = MagicMock()
        mock_p_instance.chromium.launch.return_value = mock_browser

        mock_playwright.return_value.__enter__.return_value = mock_p_instance

        results = self.scraper.search("cemento", 0, 5)
        self.assertEqual(len(results), 1)
        res = results[0]
        self.assertEqual(res["proveedor"], "homecenter_colombia")
        self.assertEqual(res["sku"], "13846")
        self.assertEqual(res["marca"], "Argos")
        self.assertEqual(res["nombre"], "Cemento Argos Gris 50kg")
        self.assertEqual(res["precio"], Decimal("32500.00"))
        self.assertEqual(res["disponibilidad"], 45)
        self.assertEqual(res["vendedor"], "Homecenter Colombia")
        self.assertTrue(res["enlace"].startswith("https://www.homecenter.com.co"))
        mock_browser.close.assert_called_once()

    @patch("playwright.sync_api.sync_playwright")
    def test_search_disponibilidad_desconocida(self, mock_playwright):
        """Verifica que sin inventario explícito no se inventen valores como 999."""
        sample_next_data = {
            "props": {
                "pageProps": {
                    "searchProps": {
                        "searchData": {
                            "results": [
                                {
                                    "skuId": "99999",
                                    "displayName": "Ladrillo Común",
                                    "prices": [{"type": "NORMAL", "price": "1200"}]
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_page = MagicMock()
        mock_page.evaluate.return_value = json.dumps(sample_next_data)
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1
        mock_page.locator.return_value = mock_locator
        mock_locator.first = mock_locator

        mock_context = MagicMock()
        mock_context.new_page.return_value = mock_page
        mock_browser = MagicMock()
        mock_browser.new_context.return_value = mock_context
        mock_p_instance = MagicMock()
        mock_p_instance.chromium.launch.return_value = mock_browser
        mock_playwright.return_value.__enter__.return_value = mock_p_instance

        results = self.scraper.search("ladrillo")
        self.assertEqual(len(results), 1)
        self.assertIsNone(results[0]["disponibilidad"])
        mock_browser.close.assert_called_once()

    @patch("playwright.sync_api.sync_playwright")
    def test_search_producto_sin_precio_omitido(self, mock_playwright):
        """Verifica que productos sin precio verificable sean ignorados."""
        sample_next_data = {
            "props": {
                "pageProps": {
                    "searchProps": {
                        "searchData": {
                            "results": [
                                {
                                    "skuId": "88888",
                                    "displayName": "Producto Descatalogado",
                                    "prices": []
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_page = MagicMock()
        mock_page.evaluate.return_value = json.dumps(sample_next_data)
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1
        mock_page.locator.return_value = mock_locator
        mock_locator.first = mock_locator

        mock_context = MagicMock()
        mock_context.new_page.return_value = mock_page
        mock_browser = MagicMock()
        mock_browser.new_context.return_value = mock_context
        mock_p_instance = MagicMock()
        mock_p_instance.chromium.launch.return_value = mock_browser
        mock_playwright.return_value.__enter__.return_value = mock_p_instance

        results = self.scraper.search("descatalogado")
        self.assertEqual(len(results), 0)

    @patch("playwright.sync_api.sync_playwright")
    def test_search_selector_inexistente_no_falla(self, mock_playwright):
        """Verifica que si no encuentra la caja de búsqueda por count() == 0, maneja adecuadamente."""
        sample_next_data = {
            "props": {
                "pageProps": {
                    "searchProps": {
                        "searchData": {"results": []}
                    }
                }
            }
        }

        mock_page = MagicMock()
        mock_page.evaluate.return_value = json.dumps(sample_next_data)
        mock_locator = MagicMock()
        mock_locator.count.return_value = 0
        mock_page.locator.return_value = mock_locator
        mock_locator.first = mock_locator

        mock_context = MagicMock()
        mock_context.new_page.return_value = mock_page
        mock_browser = MagicMock()
        mock_browser.new_context.return_value = mock_context
        mock_p_instance = MagicMock()
        mock_p_instance.chromium.launch.return_value = mock_browser
        mock_playwright.return_value.__enter__.return_value = mock_p_instance

        results = self.scraper.search("arena")
        self.assertEqual(len(results), 0)
        mock_browser.close.assert_called_once()

    @patch("playwright.sync_api.sync_playwright")
    def test_search_error_navegacion_cierra_navegador(self, mock_playwright):
        """Verifica que si falla page.goto, se capture la excepción y se libere el navegador."""
        mock_page = MagicMock()
        mock_page.goto.side_effect = Exception("ERR_NAME_NOT_RESOLVED")

        mock_context = MagicMock()
        mock_context.new_page.return_value = mock_page
        mock_browser = MagicMock()
        mock_browser.new_context.return_value = mock_context
        mock_p_instance = MagicMock()
        mock_p_instance.chromium.launch.return_value = mock_browser
        mock_playwright.return_value.__enter__.return_value = mock_p_instance

        with self.assertRaises(ScraperConnectionError):
            self.scraper.search("cemento")

        mock_browser.close.assert_called_once()

    @patch("playwright.sync_api.sync_playwright")
    def test_search_missing_next_data(self, mock_playwright):
        mock_page = MagicMock()
        mock_page.evaluate.return_value = None
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1
        mock_page.locator.return_value = mock_locator
        mock_locator.first = mock_locator

        mock_context = MagicMock()
        mock_context.new_page.return_value = mock_page
        mock_browser = MagicMock()
        mock_browser.new_context.return_value = mock_context
        mock_p_instance = MagicMock()
        mock_p_instance.chromium.launch.return_value = mock_browser
        mock_playwright.return_value.__enter__.return_value = mock_p_instance

        with self.assertRaises(ScraperInvalidResponseError):
            self.scraper.search("cemento")

        mock_browser.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
