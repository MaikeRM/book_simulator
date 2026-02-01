# 📊 Order Book Simulator

Simulador realista de order book (livro de ofertas) com suporte a múltiplos tipos de ativos e mercados.

## 🚀 Quick Start

```bash
# Instalar dependências
pip install rich

# Executar com menu de seleção
python src/terminal/orderbook_terminal_v2.py

# Executar direto com um ativo específico
python src/terminal/orderbook_terminal_v2.py BTCUSD
python src/terminal/orderbook_terminal_v2.py AAPL
python src/terminal/orderbook_terminal_v2.py EURUSD
```

## 📦 Ativos Disponíveis

### Crypto

| Símbolo | Nome     | Preço Inicial | Características         |
| ------- | -------- | ------------- | ----------------------- |
| BTCUSD  | Bitcoin  | $50,000       | Alta volatilidade, 24/7 |
| ETHUSD  | Ethereum | $3,000        | Volátil, alta liquidez  |
| MEMEUSD | MemeCoin | $0.00001      | Extremamente volátil    |

### Stocks

| Símbolo | Nome        | Preço Inicial | Características                |
| ------- | ----------- | ------------- | ------------------------------ |
| AAPL    | Apple Inc.  | $180          | Ultra líquido, horário regular |
| SPY     | S&P 500 ETF | $450          | Mais líquido do mundo          |
| XYZZ    | Penny Stock | $0.50         | Ilíquido, alto spread          |

### Forex

| Símbolo | Nome         | Preço Inicial | Características  |
| ------- | ------------ | ------------- | ---------------- |
| EURUSD  | Euro/Dollar  | 1.0850        | Par mais líquido |
| GBPUSD  | Libra/Dollar | 1.2650        | "Cable"          |

### Futures/Commodities

| Símbolo | Nome          | Preço Inicial | Características  |
| ------- | ------------- | ------------- | ---------------- |
| GC      | Gold Futures  | $2,000        | Safe haven       |
| CL      | Crude Oil WTI | $75           | Volátil, sazonal |

## 🎮 Features

### Implementado (Fase 1)

- ✅ Sistema de configuração de ativos (`AssetConfig`)
- ✅ Presets para 10 ativos diferentes
- ✅ Parâmetros de liquidez configuráveis
- ✅ Parâmetros de volatilidade configuráveis
- ✅ Tipos de ordem: Market, Limit, Stop, Iceberg
- ✅ Matching engine com price-time priority
- ✅ Visualização em terminal com Rich
- ✅ Estatísticas: VWAP, High/Low, Volume

### Próximas Fases

- 🔜 Fase 2: Agentes de mercado (Market Makers, Institucionais)
- 🔜 Fase 3: Dinâmicas realistas (GARCH, Market Impact)
- 🔜 Fase 4: Ordens avançadas e horários de mercado

## 🏗️ Estrutura do Projeto

```
book_simulator/
├── src/
│   ├── core/                      # Módulo principal
│   │   ├── __init__.py
│   │   ├── asset_config.py        # Configuração de ativos
│   │   ├── order.py               # Classes de ordem
│   │   ├── trade.py               # Classes de trade
│   │   └── orderbook.py           # Motor do order book
│   │
│   └── terminal/
│       ├── orderbook_terminal.py  # Versão original
│       └── orderbook_terminal_v2.py # Nova versão
│
├── config/
│   └── asset_presets.json         # Presets em JSON
│
└── README.md
```

## 🔧 Customização

### Criar um ativo customizado

```python
from src.core import AssetConfig, AssetClass, VolatilityConfig

config = AssetConfig(
    symbol="MYSTOCK",
    name="My Custom Stock",
    asset_class=AssetClass.STOCKS,
    initial_price=50.0,
    tick_size=0.01,
    lot_size=1.0,
    volatility_config=VolatilityConfig(
        base_volatility=0.05,  # 5% diário
        jump_probability=0.01   # 1% chance de flash crash
    )
)
```

### Parâmetros de Liquidez

```python
from src.core import LiquidityConfig

liq = LiquidityConfig(
    avg_order_size=100.0,       # Tamanho médio de ordem
    book_depth_levels=10,       # Níveis de profundidade
    orders_per_level=5,         # Ordens por nível
    cancel_rate=0.3,            # Taxa de cancelamento
    market_order_rate=0.4,      # Taxa de ordens a mercado
    impact_coefficient=0.1      # Kyle's lambda (impacto)
)
```

## 📊 Visualização

```
╔══════════════════════════════════════════════════════════════╗
║    📊 BTCUSD - Bitcoin [CRYPTO]                              ║
╠══════════════════════════════════════════════════════════════╣
║ 📏 Tick: 0.01  📦 Lot: 0.0001  🕐 24/7  💧 ultra_high        ║
╠══════════════════════════════════════════════════════════════╣
║ 💰 Último: $50,123.45   📈 Max: $50,200   📉 Min: $49,950   ║
║ ▲ +0.25%                ↔️ Spread: $0.50 (1.0bps)            ║
╠═══════════════════════════════╦══════════════════════════════╣
║        📖 BOOK DE OFERTAS     ║     📋 NEGOCIAÇÕES           ║
║  BID      │  QTY  │  ASK      ║  HORA      PREÇO    QTD      ║
║  50123.00 │ 1.234 │ 50123.50  ║  14:32:15  50123.45 0.5 ↑   ║
║  50122.50 │ 2.100 │ 50124.00  ║  14:32:14  50123.00 0.3 ↓   ║
║  50122.00 │ 0.890 │ 50124.50  ║  14:32:13  50122.50 1.2 ↓   ║
╚═══════════════════════════════╩══════════════════════════════╝
```

## 📚 Referências

- Inspirado em: PyMicrostructure, ABIDES-Gym
- Modelos: Avellaneda-Stoikov, Kyle's Lambda
