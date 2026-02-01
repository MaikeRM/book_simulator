"""
Market Engine - Orquestrador principal do mercado
Integra OrderBook, MatchingEngine, PriceGenerator e Traders
"""
from typing import List, Optional, Dict, Any
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

from .asset_config import AssetConfig, AssetPresets
from .order import Order, OrderSide, OrderType, OrderStatus
from .trade import Trade, TradeStats
from .orderbook import OrderBook
from .matching_engine import MatchingEngine
from .price_generator import (
    PriceModel, BasePriceGenerator, 
    PriceGeneratorFactory, JumpDiffusionGenerator
)
from .traders import (
    BaseTrader, TraderType, TraderFactory,
    NoiseTrader, MarketMaker, InformedTrader, InstitutionalTrader
)


@dataclass
class MarketState:
    """Estado atual do mercado"""
    step: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    is_open: bool = True
    volatility_regime: str = "normal"  # low, normal, high, extreme


class MarketEngine:
    """
    Motor principal do mercado.
    Orquestra todos os componentes para simular um mercado realista.
    """
    
    def __init__(self, config: AssetConfig, 
                 price_model: PriceModel = PriceModel.JUMP_DIFFUSION,
                 create_traders: bool = True):
        
        self.config = config
        self.book = OrderBook(config)
        self.matching_engine = MatchingEngine(config)
        self.price_generator = PriceGeneratorFactory.create(price_model, config)
        self.stats = TradeStats()
        self.state = MarketState()
        
        # Traders
        self.traders: List[BaseTrader] = []
        if create_traders:
            self._create_traders()
        
        # Histórico
        self.trade_history: deque = deque(maxlen=10000)
        self.price_history: deque = deque(maxlen=10000)
        self.price_history.append(config.initial_price)
        
        # Inicializa o book
        self._initialize_book()
    
    def _create_traders(self):
        """Cria participantes de mercado baseado na config"""
        self.traders = TraderFactory.create_market_participants(self.config)
    
    def _initialize_book(self):
        """Inicializa o book com ordens dos market makers"""
        liq = self.config.liquidity_config
        mid = self.config.initial_price
        tick = self.config.tick_size
        spread = self.config.get_spread_value()
        
        # Inicialização básica enquanto MMs não atuam
        for i in range(liq.book_depth_levels):
            for _ in range(liq.orders_per_level):
                import random
                # Bids
                bid_price = mid - spread/2 - (i * tick)
                bid_size = max(
                    self.config.min_order_size,
                    abs(random.gauss(liq.avg_order_size, liq.order_size_std))
                )
                bid_order = Order.limit_order(
                    side=OrderSide.BID,
                    price=bid_price,
                    size=bid_size,
                    trader_id="init"
                )
                self.book.add_order(bid_order)
                
                # Asks
                ask_price = mid + spread/2 + (i * tick)
                ask_size = max(
                    self.config.min_order_size,
                    abs(random.gauss(liq.avg_order_size, liq.order_size_std))
                )
                ask_order = Order.limit_order(
                    side=OrderSide.ASK,
                    price=ask_price,
                    size=ask_size,
                    trader_id="init"
                )
                self.book.add_order(ask_order)
    
    def step(self) -> Dict[str, Any]:
        """
        Executa um passo da simulação.
        
        Returns:
            Dicionário com estatísticas do step
        """
        self.state.step += 1
        self.state.timestamp = datetime.now()
        
        step_trades = []
        step_orders = []
        
        # 1. Cada trader gera ordens
        for trader in self.traders:
            orders = trader.generate_orders(self.book)
            for order in orders:
                trades = self.book.add_order(order)
                step_trades.extend(trades)
                step_orders.append(order)
                
                # Atualiza estatísticas
                for trade in trades:
                    self.stats.update(trade)
                    self.trade_history.append(trade)
        
        # 2. Atualiza preço com base nos trades ou generator
        if step_trades:
            current_price = step_trades[-1].price
        else:
            current_price = self.book.mid_price
        
        self.price_history.append(current_price)
        
        # 3. Limpa ordens expiradas/canceladas do book
        self._cleanup_book()
        
        return {
            "step": self.state.step,
            "trades": len(step_trades),
            "orders": len(step_orders),
            "price": current_price,
            "spread": self.book.spread,
            "bid_depth": len([o for o in self.book.bids if o.is_active]),
            "ask_depth": len([o for o in self.book.asks if o.is_active])
        }
    
    def _cleanup_book(self):
        """Remove ordens inativas do book"""
        max_orders = self.config.liquidity_config.book_depth_levels * 5
        self.book.bids = [o for o in self.book.bids if o.is_active][:max_orders]
        self.book.asks = [o for o in self.book.asks if o.is_active][:max_orders]
    
    def add_trader(self, trader: BaseTrader):
        """Adiciona um trader ao mercado"""
        self.traders.append(trader)
    
    def remove_trader(self, trader_id: str) -> bool:
        """Remove um trader do mercado"""
        for i, trader in enumerate(self.traders):
            if trader.id == trader_id:
                self.traders.pop(i)
                return True
        return False
    
    def get_market_summary(self) -> Dict[str, Any]:
        """Retorna resumo do estado do mercado"""
        return {
            "symbol": self.config.symbol,
            "current_price": self.book.current_price,
            "mid_price": self.book.mid_price,
            "spread": self.book.spread,
            "spread_bps": self.book.spread_bps,
            "best_bid": self.book.best_bid_price,
            "best_ask": self.book.best_ask_price,
            "volume": self.stats.total_volume,
            "trades": self.stats.total_trades,
            "high": self.stats.high,
            "low": self.stats.low,
            "vwap": self.stats.vwap,
            "price_change_pct": self.stats.price_change_pct,
            "bid_depth": len([o for o in self.book.bids if o.is_active]),
            "ask_depth": len([o for o in self.book.asks if o.is_active]),
            "num_traders": len(self.traders),
            "step": self.state.step
        }
    
    def get_trader_summary(self) -> List[Dict[str, Any]]:
        """Retorna resumo de todos os traders"""
        return [
            {
                "id": t.id,
                "type": t.trader_type.value,
                "position": t.state.position,
                "pnl": t.state.pnl,
                "orders_placed": t.state.orders_placed,
                "orders_filled": t.state.orders_filled
            }
            for t in self.traders
        ]
    
    @classmethod
    def from_preset(cls, symbol: str, **kwargs) -> 'MarketEngine':
        """Cria engine a partir de um preset"""
        config = AssetPresets.get_by_symbol(symbol)
        if config is None:
            raise ValueError(f"Preset não encontrado: {symbol}")
        return cls(config, **kwargs)
