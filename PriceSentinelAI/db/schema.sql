-- PriceSentinel AI - Database Schema Concept

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Lojas e Agregadores
CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL, -- ex: 'Mercado Livre', 'Pelando'
    base_url VARCHAR(255) NOT NULL,
    scraper_strategy VARCHAR(50) NOT NULL, -- 'playwright', 'bs4', 'api'
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Produtos Normalizados (A base de conhecimento da IA)
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    normalized_name VARCHAR(255) NOT NULL, -- ex: 'Apple iPhone 15 Pro Max 256GB'
    brand VARCHAR(100),
    category VARCHAR(100),
    attributes JSONB, -- {'storage': '256GB', 'color': 'Titanium', 'ram': '8GB'}
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- URLs de Produtos Específicos por Loja
CREATE TABLE product_links (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID REFERENCES products(id),
    source_id UUID REFERENCES sources(id),
    url TEXT UNIQUE NOT NULL,
    raw_title VARCHAR(500), -- O título exato da loja
    is_active BOOLEAN DEFAULT TRUE,
    last_scraped_at TIMESTAMP WITH TIME ZONE
);

-- Histórico de Preços (Time-Series Data)
CREATE TABLE price_history (
    id BIGSERIAL PRIMARY KEY,
    product_link_id UUID REFERENCES product_links(id),
    price DECIMAL(10, 2) NOT NULL,
    discount_price DECIMAL(10, 2),
    is_available BOOLEAN DEFAULT TRUE,
    ai_confidence_score DECIMAL(3, 2), -- 0.0 to 1.0 (Confiança da IA de que não é fraude)
    sentiment_score DECIMAL(3, 2), -- -1.0 a 1.0 (Baseado em comentários para agregadores)
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_price_history_link_time ON price_history(product_link_id, scraped_at DESC);

-- Alertas de Usuários
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL, -- Refere-se à tabela de usuários (omitida aqui)
    product_id UUID REFERENCES products(id),
    target_price DECIMAL(10, 2) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
