"""
Asset Configuration System
Define as características de diferentes tipos de ativos e mercados
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import time


class AssetClass(Enum):
    """Classe de ativo"""
    CRYPTO = "crypto"
    FOREX = "forex"
    STOCKS = "stocks"
    FUTURES = "futures"
    COMMODITIES = "commodities"
    INDEX = "index"


class LiquidityProfile(Enum):
    """Perfil de liquidez do ativo"""
    ULTRA_HIGH = "ultra_high"   # BTC, EUR/USD, SPY
    HIGH = "high"               # ETH, major stocks
    MEDIUM = "medium"           # mid-cap stocks, minor forex
    LOW = "low"                 # small caps, exotic pairs
    ILLIQUID = "illiquid"       # penny stocks, exotic crypto


class TradingSession(Enum):
    """Sessão de trading"""
    CONTINUOUS = "24/7"         # Crypto
    FOREX = "24/5"              # Forex (fecha fim de semana)
    US_REGULAR = "us_regular"   # 9:30-16:00 ET
    US_EXTENDED = "us_extended" # Pre/After market
    EU_REGULAR = "eu_regular"   # Bolsas europeias
    ASIA_REGULAR = "asia_regular"  # Tokyo, Hong Kong


@dataclass
class SessionHours:
    """Horários de uma sessão de trading"""
    market_open: time = field(default_factory=lambda: time(9, 30))
    market_close: time = field(default_factory=lambda: time(16, 0))
    pre_market_open: Optional[time] = None
    after_market_close: Optional[time] = None
    timezone: str = "America/New_York"
    
    def is_market_open(self, current_time: time) -> bool:
        """Verifica se o mercado está aberto"""
        return self.market_open <= current_time <= self.market_close


@dataclass
class VolatilityConfig:
    """Configuração de volatilidade do ativo"""
    base_volatility: float = 0.02       # Volatilidade base diária (2%)
    intraday_pattern: bool = True       # Padrão U-shape (maior no open/close)
    garch_enabled: bool = False         # Clustering de volatilidade
    jump_probability: float = 0.001     # Probabilidade de salto (flash crash)
    jump_magnitude: float = 0.05        # Magnitude do salto (5%)
    
    # Multiplicadores por período
    open_multiplier: float = 1.5        # Volatilidade maior na abertura
    close_multiplier: float = 1.3       # Volatilidade maior no fechamento
    lunch_multiplier: float = 0.7       # Volatilidade menor no almoço


@dataclass
class LiquidityConfig:
    """Configuração de liquidez do ativo"""
    avg_order_size: float = 1.0         # Tamanho médio de ordem
    order_size_std: float = 0.5         # Desvio padrão do tamanho
    book_depth_levels: int = 10         # Níveis de profundidade no book
    orders_per_level: int = 3           # Ordens por nível de preço
    cancel_rate: float = 0.3            # Taxa de cancelamento
    market_order_rate: float = 0.4      # Taxa de ordens a mercado
    
    # Market Impact
    impact_coefficient: float = 0.1     # Kyle's lambda (impacto de preço)
    resilience: float = 0.5             # Velocidade de recuperação do book


@dataclass
class SpreadConfig:
    """Configuração de spread do ativo"""
    base_spread_bps: float = 1.0        # Spread base em basis points
    min_spread_ticks: int = 1           # Spread mínimo em ticks
    spread_volatility_factor: float = 1.5  # Multiplicador quando vol alta
    spread_liquidity_factor: float = 2.0   # Multiplicador quando liquidez baixa


@dataclass 
class AssetConfig:
    """
    Configuração completa de um ativo.
    Define todas as características necessárias para simular um mercado realista.
    """
    # Identificação
    symbol: str
    name: str
    asset_class: AssetClass
    
    # Moedas (para forex e crypto)
    base_currency: str = "USD"
    quote_currency: str = "USD"
    
    # Preços e tamanhos
    initial_price: float = 100.0
    tick_size: float = 0.01             # Menor variação de preço
    lot_size: float = 1.0               # Tamanho mínimo de ordem
    min_order_size: float = 0.01
    max_order_size: float = 10000.0
    
    # Precisão de exibição
    price_decimals: int = 2
    size_decimals: int = 4
    
    # Sessão de trading
    trading_session: TradingSession = TradingSession.CONTINUOUS
    session_hours: SessionHours = field(default_factory=SessionHours)
    
    # Perfis
    liquidity_profile: LiquidityProfile = LiquidityProfile.MEDIUM
    volatility_config: VolatilityConfig = field(default_factory=VolatilityConfig)
    liquidity_config: LiquidityConfig = field(default_factory=LiquidityConfig)
    spread_config: SpreadConfig = field(default_factory=SpreadConfig)
    
    # Configuração de agentes (quantos de cada tipo)
    agent_config: Dict[str, int] = field(default_factory=lambda: {
        "market_makers": 2,
        "noise_traders": 10,
        "informed_traders": 3,
        "institutional": 1
    })
    
    # Metadata
    description: str = ""
    tags: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validações e ajustes após inicialização"""
        # Ajusta decimais baseado no tick_size se não especificado
        if self.tick_size >= 1:
            self.price_decimals = 0
        elif self.tick_size >= 0.1:
            self.price_decimals = 1
        elif self.tick_size >= 0.01:
            self.price_decimals = 2
        elif self.tick_size >= 0.001:
            self.price_decimals = 3
        else:
            self.price_decimals = 4
    
    def format_price(self, price: float) -> str:
        """Formata preço de acordo com a precisão do ativo"""
        return f"{price:.{self.price_decimals}f}"
    
    def format_size(self, size: float) -> str:
        """Formata tamanho de ordem"""
        return f"{size:.{self.size_decimals}f}"
    
    def round_price(self, price: float) -> float:
        """Arredonda preço para o tick size mais próximo"""
        return round(price / self.tick_size) * self.tick_size
    
    def round_size(self, size: float) -> float:
        """Arredonda tamanho para o lot size mais próximo"""
        return round(size / self.lot_size) * self.lot_size
    
    def get_spread_value(self) -> float:
        """Retorna o spread em valor absoluto"""
        spread_bps = self.spread_config.base_spread_bps
        return self.initial_price * spread_bps / 10000
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte configuração para dicionário"""
        return {
            "symbol": self.symbol,
            "name": self.name,
            "asset_class": self.asset_class.value,
            "base_currency": self.base_currency,
            "quote_currency": self.quote_currency,
            "initial_price": self.initial_price,
            "tick_size": self.tick_size,
            "lot_size": self.lot_size,
            "liquidity_profile": self.liquidity_profile.value,
            "trading_session": self.trading_session.value,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AssetConfig':
        """Cria configuração a partir de dicionário"""
        # Converte enums
        if isinstance(data.get('asset_class'), str):
            data['asset_class'] = AssetClass(data['asset_class'])
        if isinstance(data.get('liquidity_profile'), str):
            data['liquidity_profile'] = LiquidityProfile(data['liquidity_profile'])
        if isinstance(data.get('trading_session'), str):
            data['trading_session'] = TradingSession(data['trading_session'])
        
        return cls(**data)


# =============================================================================
# PRESETS - Configurações pré-definidas para ativos populares
# =============================================================================

class AssetPresets:
    """Fábrica de presets para ativos comuns"""
    
    @staticmethod
    def bitcoin() -> AssetConfig:
        """Bitcoin/USD - Crypto de alta liquidez"""
        return AssetConfig(
            symbol="BTCUSD",
            name="Bitcoin",
            asset_class=AssetClass.CRYPTO,
            base_currency="BTC",
            quote_currency="USD",
            initial_price=50000.0,
            tick_size=0.01,
            lot_size=0.0001,
            min_order_size=0.0001,
            max_order_size=100.0,
            price_decimals=2,
            size_decimals=4,
            trading_session=TradingSession.CONTINUOUS,
            liquidity_profile=LiquidityProfile.ULTRA_HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.03,       # 3% diário
                intraday_pattern=False,     # Sem padrão intraday (24/7)
                garch_enabled=True,
                jump_probability=0.005,     # Flash crashes mais comuns
                jump_magnitude=0.08
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=0.5,
                order_size_std=0.3,
                book_depth_levels=15,
                orders_per_level=5,
                cancel_rate=0.4,
                market_order_rate=0.35,
                impact_coefficient=0.05
            ),
            spread_config=SpreadConfig(
                base_spread_bps=1.0,
                min_spread_ticks=1
            ),
            description="Bitcoin - Principal criptomoeda, altamente volátil",
            tags=["crypto", "major", "volatile"]
        )
    
    @staticmethod
    def ethereum() -> AssetConfig:
        """Ethereum/USD"""
        return AssetConfig(
            symbol="ETHUSD",
            name="Ethereum",
            asset_class=AssetClass.CRYPTO,
            base_currency="ETH",
            quote_currency="USD",
            initial_price=3000.0,
            tick_size=0.01,
            lot_size=0.001,
            min_order_size=0.001,
            max_order_size=500.0,
            trading_session=TradingSession.CONTINUOUS,
            liquidity_profile=LiquidityProfile.HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.04,
                jump_probability=0.008,
                jump_magnitude=0.10
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=1.0,
                book_depth_levels=12,
                orders_per_level=4
            ),
            spread_config=SpreadConfig(base_spread_bps=2.0),
            description="Ethereum - Segunda maior criptomoeda",
            tags=["crypto", "major", "defi"]
        )
    
    @staticmethod
    def apple() -> AssetConfig:
        """Apple Inc. - Stock"""
        return AssetConfig(
            symbol="AAPL",
            name="Apple Inc.",
            asset_class=AssetClass.STOCKS,
            base_currency="AAPL",
            quote_currency="USD",
            initial_price=180.0,
            tick_size=0.01,
            lot_size=1.0,
            min_order_size=1.0,
            max_order_size=10000.0,
            price_decimals=2,
            size_decimals=0,
            trading_session=TradingSession.US_REGULAR,
            session_hours=SessionHours(
                market_open=time(9, 30),
                market_close=time(16, 0),
                pre_market_open=time(4, 0),
                after_market_close=time(20, 0),
                timezone="America/New_York"
            ),
            liquidity_profile=LiquidityProfile.ULTRA_HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.015,      # 1.5% diário
                intraday_pattern=True,
                open_multiplier=1.8,
                close_multiplier=1.5,
                lunch_multiplier=0.6
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=100.0,
                order_size_std=50.0,
                book_depth_levels=10,
                orders_per_level=10,
                cancel_rate=0.5,
                market_order_rate=0.3,
                impact_coefficient=0.02
            ),
            spread_config=SpreadConfig(
                base_spread_bps=0.5,
                min_spread_ticks=1
            ),
            agent_config={
                "market_makers": 5,
                "noise_traders": 20,
                "informed_traders": 5,
                "institutional": 3
            },
            description="Apple Inc. - Ação de alta liquidez NASDAQ",
            tags=["stocks", "tech", "mega_cap", "nasdaq"]
        )
    
    @staticmethod
    def spy() -> AssetConfig:
        """SPY ETF - S&P 500"""
        return AssetConfig(
            symbol="SPY",
            name="SPDR S&P 500 ETF",
            asset_class=AssetClass.INDEX,
            initial_price=450.0,
            tick_size=0.01,
            lot_size=1.0,
            trading_session=TradingSession.US_REGULAR,
            liquidity_profile=LiquidityProfile.ULTRA_HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.01,
                intraday_pattern=True
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=200.0,
                book_depth_levels=20,
                orders_per_level=15,
                impact_coefficient=0.01
            ),
            spread_config=SpreadConfig(base_spread_bps=0.3),
            description="ETF mais líquido do mundo - S&P 500",
            tags=["etf", "index", "ultra_liquid"]
        )
    
    @staticmethod
    def eurusd() -> AssetConfig:
        """EUR/USD - Major Forex Pair"""
        return AssetConfig(
            symbol="EURUSD",
            name="Euro/US Dollar",
            asset_class=AssetClass.FOREX,
            base_currency="EUR",
            quote_currency="USD",
            initial_price=1.0850,
            tick_size=0.00001,          # Pip fraction
            lot_size=1000.0,            # Mini lot
            min_order_size=1000.0,
            max_order_size=10000000.0,
            price_decimals=5,
            size_decimals=0,
            trading_session=TradingSession.FOREX,
            liquidity_profile=LiquidityProfile.ULTRA_HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.005,      # 0.5% diário
                intraday_pattern=True,
                garch_enabled=True,
                jump_probability=0.0001,
                jump_magnitude=0.01
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=100000.0,
                order_size_std=50000.0,
                book_depth_levels=10,
                orders_per_level=20,
                cancel_rate=0.6,
                market_order_rate=0.25,
                impact_coefficient=0.001
            ),
            spread_config=SpreadConfig(
                base_spread_bps=0.1,        # ~1 pip spread
                min_spread_ticks=1
            ),
            agent_config={
                "market_makers": 10,
                "noise_traders": 30,
                "informed_traders": 5,
                "institutional": 5
            },
            description="EUR/USD - Par mais líquido do Forex",
            tags=["forex", "major", "g10"]
        )
    
    @staticmethod
    def gbpusd() -> AssetConfig:
        """GBP/USD - Cable"""
        return AssetConfig(
            symbol="GBPUSD",
            name="British Pound/US Dollar",
            asset_class=AssetClass.FOREX,
            base_currency="GBP",
            quote_currency="USD",
            initial_price=1.2650,
            tick_size=0.00001,
            lot_size=1000.0,
            price_decimals=5,
            trading_session=TradingSession.FOREX,
            liquidity_profile=LiquidityProfile.HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.007,
                garch_enabled=True
            ),
            spread_config=SpreadConfig(base_spread_bps=0.15),
            description="GBP/USD - Cable",
            tags=["forex", "major", "g10"]
        )
    
    @staticmethod
    def gold_futures() -> AssetConfig:
        """Gold Futures - GC"""
        return AssetConfig(
            symbol="GC",
            name="Gold Futures",
            asset_class=AssetClass.FUTURES,
            base_currency="XAU",
            quote_currency="USD",
            initial_price=2000.0,
            tick_size=0.10,
            lot_size=1.0,               # 1 contract = 100 oz
            min_order_size=1.0,
            max_order_size=500.0,
            price_decimals=2,
            size_decimals=0,
            trading_session=TradingSession.US_EXTENDED,
            liquidity_profile=LiquidityProfile.HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.012,
                intraday_pattern=True
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=5.0,
                book_depth_levels=10,
                orders_per_level=8
            ),
            spread_config=SpreadConfig(base_spread_bps=0.5),
            description="Gold Futures - COMEX",
            tags=["futures", "commodities", "safe_haven"]
        )
    
    @staticmethod
    def crude_oil() -> AssetConfig:
        """Crude Oil Futures - CL"""
        return AssetConfig(
            symbol="CL",
            name="Crude Oil WTI Futures",
            asset_class=AssetClass.FUTURES,
            base_currency="OIL",
            quote_currency="USD",
            initial_price=75.0,
            tick_size=0.01,
            lot_size=1.0,               # 1 contract = 1000 barrels
            price_decimals=2,
            trading_session=TradingSession.US_EXTENDED,
            liquidity_profile=LiquidityProfile.HIGH,
            volatility_config=VolatilityConfig(
                base_volatility=0.025,
                jump_probability=0.01,
                jump_magnitude=0.05
            ),
            spread_config=SpreadConfig(base_spread_bps=1.0),
            description="WTI Crude Oil Futures - NYMEX",
            tags=["futures", "commodities", "energy"]
        )
    
    @staticmethod
    def penny_stock() -> AssetConfig:
        """Penny Stock - Baixa liquidez para simular mercados ilíquidos"""
        return AssetConfig(
            symbol="XYZZ",
            name="XYZ Corp (Penny)",
            asset_class=AssetClass.STOCKS,
            initial_price=0.50,
            tick_size=0.0001,
            lot_size=100.0,
            min_order_size=100.0,
            max_order_size=100000.0,
            price_decimals=4,
            size_decimals=0,
            trading_session=TradingSession.US_REGULAR,
            liquidity_profile=LiquidityProfile.ILLIQUID,
            volatility_config=VolatilityConfig(
                base_volatility=0.10,       # 10% diário!
                jump_probability=0.05,
                jump_magnitude=0.20
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=1000.0,
                order_size_std=2000.0,
                book_depth_levels=5,
                orders_per_level=2,
                cancel_rate=0.2,
                market_order_rate=0.5,
                impact_coefficient=0.5      # Alto impacto!
            ),
            spread_config=SpreadConfig(
                base_spread_bps=50.0,       # 0.5% spread!
                min_spread_ticks=5
            ),
            agent_config={
                "market_makers": 1,
                "noise_traders": 5,
                "informed_traders": 1,
                "institutional": 0
            },
            description="Penny Stock - Exemplo de ativo ilíquido",
            tags=["stocks", "penny", "illiquid", "risky"]
        )
    
    @staticmethod
    def meme_crypto() -> AssetConfig:
        """Meme Crypto - Alta volatilidade, liquidez variável"""
        return AssetConfig(
            symbol="MEMEUSD",
            name="MemeCoin",
            asset_class=AssetClass.CRYPTO,
            base_currency="MEME",
            quote_currency="USD",
            initial_price=0.00001,
            tick_size=0.00000001,
            lot_size=1000000.0,
            min_order_size=1000000.0,
            max_order_size=1000000000.0,
            price_decimals=8,
            size_decimals=0,
            trading_session=TradingSession.CONTINUOUS,
            liquidity_profile=LiquidityProfile.LOW,
            volatility_config=VolatilityConfig(
                base_volatility=0.20,       # 20% diário!
                jump_probability=0.10,
                jump_magnitude=0.50         # Pode dobrar/cair 50%
            ),
            liquidity_config=LiquidityConfig(
                avg_order_size=10000000.0,
                book_depth_levels=8,
                orders_per_level=3,
                impact_coefficient=0.3
            ),
            spread_config=SpreadConfig(base_spread_bps=100.0),  # 1% spread
            description="Meme Crypto - Extremamente volátil",
            tags=["crypto", "meme", "volatile", "risky"]
        )
    
    @classmethod
    def get_all_presets(cls) -> Dict[str, AssetConfig]:
        """Retorna todos os presets disponíveis"""
        return {
            "BTCUSD": cls.bitcoin(),
            "ETHUSD": cls.ethereum(),
            "AAPL": cls.apple(),
            "SPY": cls.spy(),
            "EURUSD": cls.eurusd(),
            "GBPUSD": cls.gbpusd(),
            "GC": cls.gold_futures(),
            "CL": cls.crude_oil(),
            "XYZZ": cls.penny_stock(),
            "MEMEUSD": cls.meme_crypto(),
        }
    
    @classmethod
    def get_by_symbol(cls, symbol: str) -> Optional[AssetConfig]:
        """Busca preset por símbolo"""
        presets = cls.get_all_presets()
        return presets.get(symbol.upper())
    
    @classmethod
    def get_by_asset_class(cls, asset_class: AssetClass) -> List[AssetConfig]:
        """Retorna todos os presets de uma classe de ativo"""
        return [
            config for config in cls.get_all_presets().values()
            if config.asset_class == asset_class
        ]
    
    @classmethod
    def list_symbols(cls) -> List[str]:
        """Lista todos os símbolos disponíveis"""
        return list(cls.get_all_presets().keys())
