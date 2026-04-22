import os
import json
import logging
from typing import Dict, Any, List
from dotenv import load_dotenv
import google.generativeai as genai

# Carrega variáveis do .env
load_dotenv()

logger = logging.getLogger("PriceSentinel.AI")

class GeminiProcessor:
    """
    Camada de Inteligência utilizando LLMs (Google Gemini) para Processamento de Linguagem Natural,
    Normalização e Detecção de Fraudes.
    """
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "sua_chave_gemini_aqui":
            logger.warning("GEMINI_API_KEY não configurada no .env. A API utilizará fallback/mocks se falhar!")
            self.api_key = "mock"
        else:
            self.api_key = api_key
            
        genai.configure(api_key=self.api_key)
        # Usando gemini-1.5-flash pela latência ultra-baixa em processamentos de e-commerce
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    def normalize_product(self, raw_title: str) -> Dict[str, Any]:
        """
        Recebe um título sujo (ex: "iPhone 15 PM 256GB - Preto") e estrutura os dados.
        """
        prompt = f"""
        Você é um assistente de extração de dados de e-commerce.
        Tarefa: Normalização de Produto.
        Extraia a marca, modelo normalizado, categoria e atributos deste título original: "{raw_title}".
        Responda APENAS em formato JSON estrito.
        Schema obrigatório:
        {{
            "normalized_name": "string (ex: Apple iPhone 15 Pro Max)",
            "brand": "string",
            "category": "string",
            "attributes": {{
                "storage": "string",
                "color": "string"
            }}
        }}
        """
        logger.info(f"Normalizando título via IA: {raw_title}")
        
        try:
            # response_mime_type garante que o modelo só retorne JSON parseável
            response = self.model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            return json.loads(response.text)
        except Exception as e:
            logger.error(f"Erro ao chamar Gemini na normalização: {e}. Usando mock/fallback.")
            return {
                "normalized_name": raw_title,
                "brand": "Unknown",
                "category": "Unknown",
                "attributes": {}
            }

    def analyze_offer_context(self, raw_title: str, price: float, avg_price_30_days: float, comments: List[str]) -> Dict[str, Any]:
        """
        Analisa o preço, histórico, obsolescência e os comentários da comunidade.
        """
        comments_str = json.dumps(comments) if comments else "Nenhum comentário disponível."
        
        prompt = f"""
        Você é um Arquiteto de Software, Especialista em Hardware e Negociador de E-commerce Cruel.
        Tarefa: Análise Avançada de Oferta e Risco Tecnológico.
        Produto Analisado: {raw_title}
        Preço Anunciado Atual: R$ {price:.2f}
        Média Histórica (30 Dias): R$ {avg_price_30_days:.2f}
        Comentários públicos: {comments_str}
        
        Analise a oferta com severidade técnica e financeira. Identifique saltos geracionais e uso de tecnologia defasada mascarada por promoções "Black Fraude" ou esvaziamento de estoque (Limpa Prateleira). Exemplo vital: Lembrar sempre o usuário que LG NanoCell é bem inferior a OLED, um iPhone X não justifica promoção hoje, que uma LG C3 tá parando de fabricar para a entrada da C4, etc.
        Compare fortemente o 'Preço Anunciado Atual' com a 'Média Histórica' listada para dar o veredito.
        Responda APENAS em formato JSON estrito validado.
        Schema obrigatório:
        {{
            "sentiment_score": float (-1.0 a 1.0, 1.0 = inovação barata, -1.0 = lixo eletrônico enganoso),
            "is_fraud_suspected": boolean (true se falso desconto),
            "is_outdated_tech": boolean (true se tecnologia velha vendida como premium),
            "buy_recommendation_score": float (0.0 a 10.0),
            "summary": "string (Resumo em 2-3 frases estilo consultor sênior. Ex: 'Preço ótimo, porém trata-se de arquitetura defasada e limpa estoque de TV LED antiga. O modelo X mais recente chegou perto deste valor anteontem. Fuja e guarde seu dinheiro.')"
        }}
        """
        logger.info(f"Analisando contexto avançado via IA (Média RM: {avg_price_30_days})...")
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            return json.loads(response.text)
        except Exception as e:
            logger.error(f"Erro Gemini análise avançada: {e}")
            return {
                "sentiment_score": 0.0,
                "is_fraud_suspected": False,
                "is_outdated_tech": False,
                "buy_recommendation_score": 5.0,
                "summary": "Análise IA Indisponível."
            }
