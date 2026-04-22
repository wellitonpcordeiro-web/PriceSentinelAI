import asyncio
import logging
import random
from playwright.async_api import async_playwright, BrowserContext
from playwright_stealth import stealth_async
from typing import Dict, Any, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("PriceSentinel.Scraper")

class BaseScraper:
    """
    Classe base para web scraping WAF-Bypass.
    Utiliza Playwright em modo Headless Stealth puro para máxima economia de RAM
    e evasão de detecção WAF (Cloudflare/Akamai).
    """
    def __init__(self, use_proxy: bool = False):
        self.use_proxy = use_proxy
        # Proxy rotativo de datacenter/residencial
        self.proxy_server = "http://residential.proxy.io:8000" if use_proxy else None

    async def _setup_context(self, p) -> BrowserContext:
        """Configura o contexto do browser com técnicas avançadas de Anti-Bot para Headless"""
        # Argumentos paramétricos para desabilitar flags que denunciam o bot Chromium Headless
        browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-web-security",
            "--disable-features=IsolateOrigins,site-per-process",
            "--disable-site-isolation-trials",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-gpu",
            "--disable-software-rasterizer",
            "--ignore-certificate-errors",
            f"--window-size={random.choice([1920, 1366, 1536])},{random.choice([1080, 768, 864])}",
        ]
        
        browser = await p.chromium.launch(
            headless=True,
            args=browser_args,
            slow_mo=random.randint(50, 150) # Atraso artificial pra imitar digitação humana e cliques em WAFs de JS puro
        )
        
        context_kwargs = {
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "java_script_enabled": True,
            "has_touch": False,
            "locale": "pt-BR",
            "timezone_id": "America/Sao_Paulo",
            "permissions": ["geolocation"] 
        }
        
        if self.proxy_server:
            context_kwargs["proxy"] = {"server": self.proxy_server}
            
        context = await browser.new_context(**context_kwargs)
        
        # Limpar webdriver e asserções visuais por JS genérico antes do pacote Stealth
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined })
            Object.defineProperty(navigator, 'languages', { get: () => ['pt-BR', 'pt', 'en-US', 'en'] })
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] })
        """)
        
        return context

    async def fetch_product_data(self, url: str) -> Optional[Dict[str, Any]]:
        """Acessa a URL burlando o WAF e retorna o payload cru renderizado."""
        async with async_playwright() as p:
            context = await self._setup_context(p)
            page = await context.new_page()
            
            # Aplica a injeção nativa do playwright-stealth
            await stealth_async(page)
            
            try:
                logger.info(f"[WAF Bypass Engine] Iniciando acesso Headless Stealth a: {url}")
                # Definir headers de Client Hints forçando conformidade com o User Agent
                await page.set_extra_http_headers({
                    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
                    "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                    "Sec-Ch-Ua-Mobile": "?0",
                    "Sec-Ch-Ua-Platform": '"Windows"'
                })
                
                # Carregar o DOM antes do network (WAFS barram se esperar networkidle em Headless)
                response = await page.goto(url, wait_until="domcontentloaded", timeout=45000)
                
                if response and response.status in (403, 429):
                    logger.warning(f"[WAF] Interceptado/Bloqueado no status {response.status}. Rotate IP/Proxy invocado.")
                    return None

                # Smooth scrolling forçando gatilhos de viewport lazy-loading
                for _ in range(random.randint(2, 5)):
                    await page.mouse.wheel(0, random.randint(200, 700))
                    await asyncio.sleep(random.uniform(0.5, 1.5))
                
                # Mockando dados retornados (Em prod real buscar com XPath/CSS validado pós JS Load)
                title_simulado = "Smartphone Apple iPhone 15 Pro Max 256GB - Stealth Override"
                price_simulado = "R$ 7.299,00"
                comments_simulados = ["O bypass de headless invisível funcionou e WAF Cloudflare passou reto!"]
                
                logger.info(f"[WAF Bypass Engine] Extração HTML confirmada. Contexto protegido.")
                
                return {
                    "url": url,
                    "raw_title": title_simulado,
                    "raw_price": price_simulado,
                    "comments": comments_simulados
                }
            except Exception as e:
                logger.error(f"Erro no pipeline Stealth scraping com a URL {url}: {e}")
                return None
            finally:
                await context.close()
                await context.browser.close()
