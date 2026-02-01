"""
Order - Representa uma ordem no order book
Suporta diferentes tipos de ordem e time-in-force
"""
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from typing import Optional
import uuid


class OrderSide(Enum):
    """Lado da ordem"""
    BID = "bid"     # Compra
    ASK = "ask"     # Venda
    
    @property
    def is_buy(self) -> bool:
        return self == OrderSide.BID
    
    @property
    def opposite(self) -> 'OrderSide':
        return OrderSide.ASK if self == OrderSide.BID else OrderSide.BID


class OrderType(Enum):
    """Tipo de ordem"""
    MARKET = "market"           # Executa ao melhor preço disponível
    LIMIT = "limit"             # Executa apenas no preço especificado ou melhor
    STOP = "stop"               # Ativada quando preço atinge trigger
    STOP_LIMIT = "stop_limit"   # Stop que se torna limit
    ICEBERG = "iceberg"         # Ordem grande com quantidade visível menor


class TimeInForce(Enum):
    """Duração da ordem"""
    GTC = "gtc"     # Good Till Cancelled - válida até cancelar
    DAY = "day"     # Válida apenas no dia
    IOC = "ioc"     # Immediate or Cancel - executa o que puder imediatamente
    FOK = "fok"     # Fill or Kill - tudo ou nada
    GTD = "gtd"     # Good Till Date - válida até uma data


class OrderStatus(Enum):
    """Status da ordem"""
    PENDING = "pending"         # Aguardando ativação (stop orders)
    OPEN = "open"               # Ativa no book
    PARTIALLY_FILLED = "partial"  # Parcialmente executada
    FILLED = "filled"           # Totalmente executada
    CANCELLED = "cancelled"     # Cancelada
    REJECTED = "rejected"       # Rejeitada
    EXPIRED = "expired"         # Expirada (time in force)


@dataclass
class Order:
    """
    Representa uma ordem no order book.
    
    Attributes:
        price: Preço da ordem (None para market orders)
        size: Quantidade total da ordem
        side: Lado (bid/ask)
        order_type: Tipo da ordem
        time_in_force: Duração da ordem
    """
    price: Optional[float]
    size: float
    side: OrderSide
    order_type: OrderType = OrderType.LIMIT
    time_in_force: TimeInForce = TimeInForce.GTC
    
    # Campos auto-gerados
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: datetime = field(default_factory=datetime.now)
    status: OrderStatus = OrderStatus.OPEN
    
    # Execução
    filled_size: float = 0.0
    avg_fill_price: float = 0.0
    
    # Para stop orders
    stop_price: Optional[float] = None
    
    # Para iceberg orders
    visible_size: Optional[float] = None
    
    # Identificação do trader (para simulação)
    trader_id: Optional[str] = None
    
    def __post_init__(self):
        """Validações após inicialização"""
        if self.order_type == OrderType.MARKET and self.price is not None:
            # Market orders não têm preço
            self.price = None
        
        if self.order_type in (OrderType.STOP, OrderType.STOP_LIMIT) and self.stop_price is None:
            raise ValueError("Stop orders requerem stop_price")
        
        if self.order_type == OrderType.ICEBERG:
            if self.visible_size is None:
                self.visible_size = self.size * 0.1  # 10% visível por padrão
    
    @property
    def remaining_size(self) -> float:
        """Quantidade restante a executar"""
        return self.size - self.filled_size
    
    @property
    def is_filled(self) -> bool:
        """Verifica se está totalmente executada"""
        return self.remaining_size <= 0
    
    @property
    def is_active(self) -> bool:
        """Verifica se a ordem está ativa"""
        return self.status in (OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED)
    
    @property
    def display_size(self) -> float:
        """Tamanho visível no book (para icebergs)"""
        if self.order_type == OrderType.ICEBERG and self.visible_size:
            return min(self.visible_size, self.remaining_size)
        return self.remaining_size
    
    def fill(self, size: float, price: float) -> float:
        """
        Executa parte ou toda a ordem.
        
        Returns:
            Quantidade efetivamente executada
        """
        executed = min(size, self.remaining_size)
        
        if executed > 0:
            # Atualiza preço médio
            total_value = (self.avg_fill_price * self.filled_size) + (price * executed)
            self.filled_size += executed
            self.avg_fill_price = total_value / self.filled_size
            
            # Atualiza status
            if self.is_filled:
                self.status = OrderStatus.FILLED
            else:
                self.status = OrderStatus.PARTIALLY_FILLED
        
        return executed
    
    def cancel(self) -> bool:
        """Cancela a ordem se possível"""
        if self.is_active:
            self.status = OrderStatus.CANCELLED
            return True
        return False
    
    def activate(self) -> bool:
        """Ativa ordem pendente (stop orders)"""
        if self.status == OrderStatus.PENDING:
            self.status = OrderStatus.OPEN
            return True
        return False
    
    def should_activate(self, current_price: float) -> bool:
        """Verifica se stop order deve ser ativada"""
        if self.status != OrderStatus.PENDING or self.stop_price is None:
            return False
        
        if self.side == OrderSide.BID:
            # Buy stop: ativa quando preço sobe acima do stop
            return current_price >= self.stop_price
        else:
            # Sell stop: ativa quando preço cai abaixo do stop
            return current_price <= self.stop_price
    
    def matches_price(self, price: float) -> bool:
        """Verifica se ordem pode ser executada no preço dado"""
        if self.order_type == OrderType.MARKET:
            return True
        
        if self.price is None:
            return False
        
        if self.side == OrderSide.BID:
            # Compra: aceita preço igual ou menor
            return price <= self.price
        else:
            # Venda: aceita preço igual ou maior
            return price >= self.price
    
    def __repr__(self) -> str:
        price_str = f"@{self.price:.4f}" if self.price else "@MKT"
        return f"Order({self.id}: {self.side.value} {self.remaining_size:.4f} {price_str})"
    
    def to_dict(self) -> dict:
        """Converte para dicionário"""
        return {
            "id": self.id,
            "price": self.price,
            "size": self.size,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "time_in_force": self.time_in_force.value,
            "status": self.status.value,
            "filled_size": self.filled_size,
            "remaining_size": self.remaining_size,
            "timestamp": self.timestamp.isoformat(),
            "trader_id": self.trader_id
        }
    
    @classmethod
    def market_order(cls, side: OrderSide, size: float, trader_id: str = None) -> 'Order':
        """Factory method para ordem a mercado"""
        return cls(
            price=None,
            size=size,
            side=side,
            order_type=OrderType.MARKET,
            time_in_force=TimeInForce.IOC,
            trader_id=trader_id
        )
    
    @classmethod
    def limit_order(cls, side: OrderSide, price: float, size: float, 
                    time_in_force: TimeInForce = TimeInForce.GTC,
                    trader_id: str = None) -> 'Order':
        """Factory method para ordem limitada"""
        return cls(
            price=price,
            size=size,
            side=side,
            order_type=OrderType.LIMIT,
            time_in_force=time_in_force,
            trader_id=trader_id
        )
    
    @classmethod
    def stop_order(cls, side: OrderSide, stop_price: float, size: float,
                   trader_id: str = None) -> 'Order':
        """Factory method para stop order"""
        order = cls(
            price=None,
            size=size,
            side=side,
            order_type=OrderType.STOP,
            stop_price=stop_price,
            status=OrderStatus.PENDING,
            trader_id=trader_id
        )
        return order
    
    @classmethod
    def iceberg_order(cls, side: OrderSide, price: float, total_size: float,
                      visible_size: float, trader_id: str = None) -> 'Order':
        """Factory method para iceberg order"""
        return cls(
            price=price,
            size=total_size,
            side=side,
            order_type=OrderType.ICEBERG,
            visible_size=visible_size,
            trader_id=trader_id
        )
