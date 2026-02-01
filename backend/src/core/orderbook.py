"""
OrderBook - Motor do livro de ofertas
Versão refatorada com suporte a AssetConfig
"""
from collections import deque
from typing import List, Optional, Tuple
from dataclasses import dataclass, field
import bisect

from .asset_config import AssetConfig, AssetPresets
from .order import Order, OrderSide, OrderType, OrderStatus
from .trade import Trade, TradeStats


@dataclass
class BookLevel:
    """Um nível de preço no book"""
    price: float
    orders: List[Order] = field(default_factory=list)
    
    @property
    def total_size(self) -> float:
        return sum(o.display_size for o in self.orders if o.is_active)
    
    @property
    def order_count(self) -> int:
        return len([o for o in self.orders if o.is_active])
    
    def add_order(self, order: Order):
        self.orders.append(order)
    
    def remove_order(self, order_id: str) -> Optional[Order]:
        for i, o in enumerate(self.orders):
            if o.id == order_id:
                return self.orders.pop(i)
        return None


class OrderBook:
    """
    Motor do livro de ofertas (Limit Order Book).
    Implementa matching price-time priority.
    """
    
    def __init__(self, config: AssetConfig):
        self.config = config
        self.bids: List[Order] = []
        self.asks: List[Order] = []
        self.trades: deque = deque(maxlen=100)
        self.stats = TradeStats()
        self.current_price = config.initial_price
        self.stop_orders: List[Order] = []
        
    @property
    def best_bid(self) -> Optional[Order]:
        active = [o for o in self.bids if o.is_active]
        return active[0] if active else None
    
    @property
    def best_ask(self) -> Optional[Order]:
        active = [o for o in self.asks if o.is_active]
        return active[0] if active else None
    
    @property
    def best_bid_price(self) -> Optional[float]:
        return self.best_bid.price if self.best_bid else None
    
    @property
    def best_ask_price(self) -> Optional[float]:
        return self.best_ask.price if self.best_ask else None
    
    @property
    def mid_price(self) -> float:
        if self.best_bid_price and self.best_ask_price:
            return (self.best_bid_price + self.best_ask_price) / 2
        return self.current_price
    
    @property
    def spread(self) -> float:
        if self.best_bid_price and self.best_ask_price:
            return self.best_ask_price - self.best_bid_price
        return 0.0
    
    @property
    def spread_bps(self) -> float:
        if self.mid_price > 0:
            return (self.spread / self.mid_price) * 10000
        return 0.0
    
    def _sort_bids(self):
        self.bids = [o for o in self.bids if o.is_active]
        self.bids.sort(key=lambda x: (-x.price, x.timestamp))
    
    def _sort_asks(self):
        self.asks = [o for o in self.asks if o.is_active]
        self.asks.sort(key=lambda x: (x.price, x.timestamp))
    
    def add_order(self, order: Order) -> List[Trade]:
        """Adiciona ordem ao book, retorna trades executados"""
        order.price = self.config.round_price(order.price) if order.price else None
        order.size = self.config.round_size(order.size)
        
        if order.order_type in (OrderType.STOP, OrderType.STOP_LIMIT):
            order.status = OrderStatus.PENDING
            self.stop_orders.append(order)
            return []
        
        trades = self._match_order(order)
        
        if order.is_active and order.order_type == OrderType.LIMIT:
            if order.side == OrderSide.BID:
                self.bids.append(order)
                self._sort_bids()
            else:
                self.asks.append(order)
                self._sort_asks()
        
        self._check_stop_orders()
        return trades
    
    def _match_order(self, order: Order) -> List[Trade]:
        """Executa matching da ordem contra o book"""
        trades = []
        
        if order.side == OrderSide.BID:
            book_side = self.asks
        else:
            book_side = self.bids
        
        while order.remaining_size > 0 and book_side:
            best = book_side[0]
            if not best.is_active:
                book_side.pop(0)
                continue
            
            if order.order_type == OrderType.LIMIT:
                if order.side == OrderSide.BID and best.price > order.price:
                    break
                if order.side == OrderSide.ASK and best.price < order.price:
                    break
            
            exec_size = min(order.remaining_size, best.remaining_size)
            exec_price = best.price
            
            order.fill(exec_size, exec_price)
            best.fill(exec_size, exec_price)
            
            trade = Trade(
                price=exec_price,
                size=exec_size,
                side=order.side,
                maker_order_id=best.id,
                taker_order_id=order.id,
                maker_id=best.trader_id,
                taker_id=order.trader_id
            )
            trades.append(trade)
            self.trades.appendleft(trade)
            self.stats.update(trade)
            self.current_price = exec_price
            
            if best.is_filled:
                book_side.pop(0)
        
        return trades
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancela uma ordem pelo ID"""
        for order_list in [self.bids, self.asks, self.stop_orders]:
            for order in order_list:
                if order.id == order_id:
                    return order.cancel()
        return False
    
    def _check_stop_orders(self):
        """Verifica e ativa stop orders"""
        for order in self.stop_orders[:]:
            if order.should_activate(self.current_price):
                order.activate()
                self.stop_orders.remove(order)
                if order.order_type == OrderType.STOP:
                    order.order_type = OrderType.MARKET
                self.add_order(order)
    
    def get_book_snapshot(self, levels: int = 5) -> dict:
        """Retorna snapshot do book"""
        return {
            "bids": [(o.price, o.display_size) for o in self.bids[:levels] if o.is_active],
            "asks": [(o.price, o.display_size) for o in self.asks[:levels] if o.is_active],
            "mid_price": self.mid_price,
            "spread": self.spread,
            "spread_bps": self.spread_bps
        }
    
    def format_price(self, price: float) -> str:
        return self.config.format_price(price)
    
    def format_size(self, size: float) -> str:
        return self.config.format_size(size)
