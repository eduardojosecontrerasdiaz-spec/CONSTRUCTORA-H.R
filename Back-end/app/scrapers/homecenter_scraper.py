import json
import logging
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.scrapers.base_scraper import (
    BaseScraper,
    ScraperConnectionError,
    ScraperHTTPError,
    ScraperInvalidResponseError,
    ScraperValidationError
)

logger = logging.getLogger(__name__)

class HomecenterScraper(BaseScraper):
    """
    Conector especializado para Homecenter Colombia (Sodimac).
    Extrae productos y precios en tiempo real mediante Playwright y deserialización
    del estado Next.js (__NEXT_DATA__).
    """

    BASE_URL = "https://www.homecenter.com.co/homecenter-co/"

    def __init__(self, timeout: int = 25):
        super().__init__(proveedor_nombre="homecenter_colombia", timeout=timeout)

    def _convertir_decimal(self, valor):
        """Convierte y valida un valor a Decimal con 2 cifras decimales."""
        if valor is None or isinstance(valor, bool):
            return None
        try:
            import re
            # Extraer signo negativo, dígitos y separadores
            val_clean = re.sub(r"[^\d,\.\-]", "", str(valor))
            if not val_clean or val_clean == "-":
                return None
            # En Colombia el punto suele ser miles (ej. 32.500)
            if "." in val_clean and "," not in val_clean:
                parts = val_clean.split(".")
                if len(parts) > 1 and len(parts[-1]) == 3:
                    val_clean = "".join(parts)
            val_clean = val_clean.replace(",", ".")
            dec = Decimal(val_clean).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if not dec.is_finite() or dec <= Decimal("0.00"):
                return None
            return dec
        except (InvalidOperation, ValueError, TypeError):
            return None

    def _fetch_via_http(self, query: str) -> str:
        """
        Consulta directa SSR HTTP a Homecenter Colombia para extraer __NEXT_DATA__
        sin requerir navegador headless.
        """
        import urllib.request
        import urllib.parse
        import urllib.error
        import re

        encoded = urllib.parse.quote(query.strip())
        url = f"https://www.homecenter.com.co/homecenter-co/search/?Ntt={encoded}"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-CO,es;q=0.9,en;q=0.8"
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
                m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html)
                if not m:
                    raise ScraperInvalidResponseError("No se pudo localizar el bloque __NEXT_DATA__ en la respuesta HTTP de Homecenter.")
                return m.group(1)
        except urllib.error.HTTPError as he:
            raise ScraperHTTPError(f"Error HTTP {he.code} al consultar Homecenter: {he.reason}")
        except (urllib.error.URLError, TimeoutError) as ce:
            raise ScraperConnectionError(f"Error de conexión al consultar Homecenter: {str(ce)}")
        except Exception as ge:
            if isinstance(ge, (ScraperValidationError, ScraperInvalidResponseError, ScraperHTTPError, ScraperConnectionError)):
                raise ge
            raise ScraperConnectionError(f"Fallo durante la consulta HTTP a Homecenter: {str(ge)}")

    def search(self, query: str, from_index: int = 0, to_index: int = 10) -> list:
        """
        Ejecuta la búsqueda de productos en Homecenter Colombia simulando la interacción
        de usuario para capturar el payload estructurado de Next.js, o vía SSR HTTP
        en caso de ausencia del entorno Playwright.
        """
        self._validate_params(query, from_index, to_index)

        consulta_utc = datetime.now(timezone.utc).isoformat()
        normalized_results = []
        next_data_raw = None

        has_playwright = False
        try:
            from playwright.sync_api import sync_playwright
            has_playwright = True
        except ImportError:
            has_playwright = False

        if has_playwright:
            browser = None
            try:
                with sync_playwright() as p:
                    try:
                        browser = p.chromium.launch(
                            headless=True,
                            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"]
                        )
                        context = browser.new_context(
                            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                            viewport={"width": 1280, "height": 800}
                        )
                        page = context.new_page()

                        # Navegar a la portada o búsqueda directa
                        timeout_ms = int(self.timeout * 1000)
                        page.goto(self.BASE_URL, wait_until="domcontentloaded", timeout=timeout_ms)
                        page.wait_for_timeout(2000)

                        # Localizar caja de búsqueda de Homecenter e interactuar usando count()
                        search_input = page.locator("input[placeholder='¿Qué estás buscando?']").first
                        if search_input.count() == 0:
                            search_input = page.locator("input[type='search'], input[type='text']").first

                        if search_input.count() > 0:
                            search_input.click()
                            search_input.fill("")
                            search_input.fill(query.strip())
                            page.keyboard.press("Enter")
                            page.wait_for_timeout(4500)

                        # Extraer el bloque estructurado __NEXT_DATA__
                        next_data_raw = page.evaluate("""() => {
                            const el = document.getElementById('__NEXT_DATA__');
                            return el ? el.textContent : null;
                        }""")
                    finally:
                        if browser is not None:
                            try:
                                browser.close()
                            except Exception as close_err:
                                logger.warning(f"Error al cerrar navegador de Homecenter: {close_err}")
            except Exception as e:
                if "executable doesn't exist" in str(e).lower() or "browser" in str(e).lower():
                    logger.info(f"Navegador Playwright no ejecutable, usando fallback HTTP para Homecenter...")
                    next_data_raw = self._fetch_via_http(query)
                else:
                    if isinstance(e, (ScraperValidationError, ScraperInvalidResponseError, ScraperHTTPError, ScraperConnectionError)):
                        raise
                    raise ScraperConnectionError(f"Fallo durante la navegación en Homecenter: {str(e)}")
        else:
            # Playwright no instalado: usar consulta HTTP nativa
            next_data_raw = self._fetch_via_http(query)

        try:
            if not next_data_raw:
                raise ScraperInvalidResponseError(
                    "No se pudo localizar el bloque __NEXT_DATA__ en la respuesta de Homecenter Colombia."
                )

            data = json.loads(next_data_raw)
            page_props = data.get("props", {}).get("pageProps", {})
            search_props = page_props.get("searchProps") or page_props.get("categoryProps") or {}
            search_data = search_props.get("searchData") or {}
            products = search_data.get("results") or []

            # Cortar a los índices solicitados
            sliced_products = products[from_index:to_index + 1]

            for item in sliced_products:
                if not isinstance(item, dict):
                    continue

                sku = str(item.get("skuId") or item.get("id") or "")
                name = item.get("displayName") or item.get("name") or "Producto Homecenter"
                brand = item.get("brand") or "Genérico"
                url_slug = item.get("url")
                product_url = f"https://www.homecenter.com.co{url_slug}" if url_slug else f"https://www.homecenter.com.co/homecenter-co/product/{sku}"

                prices = item.get("prices") or []
                price_normal = None
                price_internet = None

                for pr in prices:
                    p_val = pr.get("priceWithoutFormatting") or pr.get("price")
                    p_type = pr.get("type", "").upper()
                    if p_type == "NORMAL":
                        price_normal = self._convertir_decimal(p_val)
                    elif p_type in ["INTERNET", "EVENT"]:
                        price_internet = self._convertir_decimal(p_val)

                final_price = price_internet if price_internet is not None else price_normal
                if final_price is None and prices:
                    final_price = self._convertir_decimal(prices[0].get("priceWithoutFormatting") or prices[0].get("price"))

                if final_price is None:
                    continue

                # Representar disponibilidad: None si no es verificable directamente del payload
                stock_raw = item.get("stock") or item.get("inventory") or item.get("availableQuantity")
                disponibilidad = int(stock_raw) if stock_raw is not None and str(stock_raw).isdigit() else None

                normalized_results.append({
                    "proveedor": self.proveedor_nombre,
                    "nombre": name,
                    "marca": brand,
                    "referencia": sku,
                    "sku": sku,
                    "unidad": "UND",
                    "multiplicador": Decimal("1.0000"),
                    "vendedor": "Homecenter Colombia",
                    "seller_id": "sodimac_co",
                    "seller_default": True,
                    "precio": final_price,
                    "precio_lista": price_normal,
                    "disponibilidad": disponibilidad,
                    "enlace": product_url,
                    "fecha_consulta": consulta_utc
                })

            return normalized_results

        except json.JSONDecodeError as e:
            raise ScraperInvalidResponseError(f"Error decodificando JSON de Homecenter: {str(e)}")
        except Exception as e:
            if isinstance(e, (ScraperValidationError, ScraperInvalidResponseError, ScraperHTTPError, ScraperConnectionError)):
                raise
            raise ScraperConnectionError(f"Fallo durante la ejecución del scraping en Homecenter: {str(e)}")
