"""
Trade - Representa uma negociação executada
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid

from .order import OrderSide


@dataclass
class Trade:
    """Representa uma negociação executada no mercado."""
    price: float
    size: float
    side: OrderSide
    
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: datetime = field(default_factory=datetime.now)
    maker_order_id: Optional[str] = None
    taker_order_id: Optional[str] = None
    maker_id: Optional[str] = None
    taker_id: Optional[str] = None
    
    @property
    def time_str(self) -> str:
        return self.timestamp.strftime("%H:%M:%S.%f")[:-3]
    
    @property
    def value(self) -> float:
        return self.price * self.size
    
    @property
    def is_buy(self) -> bool:
        return self.side == OrderSide.BID
    
    @property
    def direction_symbol(self) -> str:
        return "↑" if self.is_buy else "↓"
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "price": self.price,
            "size": self.size,
            "side": self.side.value,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class TradeStats:
    """Estatísticas agregadas de trades"""
    total_volume: float = 0.0
    total_trades: int = 0
    high: Optional[float] = None
    low: Optional[float] = None
    open_price: Optional[float] = None
    last_price: Optional[float] = None
    vwap: float = 0.0
    _sum_pv: float = field(default=0.0, repr=False)
    
    def update(self, trade: Trade):
        if self.open_price is None:
            self.open_price = trade.price
            self.high = trade.price
            self.low = trade.price
        
        self.high = max(self.high, trade.price)
        self.low = min(self.low, trade.price)
        self.total_trades += 1
        self.total_volume += trade.size
        self.last_price = trade.price
        self._sum_pv += trade.price * trade.size
        if self.total_volume > 0:
            self.vwap = self._sum_pv / self.total_volume
    
    @property
    def price_change(self) -> float:
        """Variação de preço desde abertura"""
        if self.open_price and self.last_price:
            return self.last_price - self.open_price
        return 0.0
    
    @property
    def price_change_pct(self) -> float:
        """Variação percentual de preço"""
        if self.open_price and self.open_price > 0:
            return (self.price_change / self.open_price) * 100
        return 0.0

