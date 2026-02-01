"""
Traders - Agentes de mercado com diferentes comportamentos
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, TYPE_CHECKING
from enum import Enum
import random
import uuid

from .order import Order, OrderSide, OrderType, TimeInForce
from .asset_config import AssetConfig

if TYPE_CHECKING:
    from .orderbook import OrderBook


class TraderType(Enum):
    """Tipos de traders"""
    NOISE = "noise"
    MARKET_MAKER = "market_maker"
    INFORMED = "informed"
    INSTITUTIONAL = "institutional"
    RETAIL = "retail"


@dataclass
class TraderState:
    """Estado do trader"""
    position: float = 0.0          # Posição atual
    cash: float = 100000.0         # Cash disponível
    pnl: float = 0.0               # P&L realizado
    unrealized_pnl: float = 0.0    # P&L não realizado
    orders_placed: int = 0
    orders_filled: int = 0
    orders_cancelled: int = 0


@dataclass
class TraderConfig:
    """Configuração do trader"""
    order_size_mean: float = 1.0
    order_size_std: float = 0.5
    order_frequency: float = 0.5   # Probabilidade de agir por step
    max_position: float = 100.0
    risk_aversion: float = 0.5     # 0 = agressivo, 1 = conservador


class BaseTrader(ABC):
    """Classe base para todos os traders"""
    
    def __init__(self, config: AssetConfig, trader_config: Optional[TraderConfig] = None):
        self.id = f"{self.trader_type.value}_{str(uuid.uuid4())[:6]}"
        self.asset_config = config
        self.trader_config = trader_config or TraderConfig()
        self.state = TraderState()
        self.active_orders: List[Order] = []
    
    @property
    @abstractmethod
    def trader_type(self) -> TraderType:
        """Tipo do trader"""
        pass
    
    @abstractmethod
    def generate_orders(self, book: 'OrderBook') -> List[Order]:
        """Gera ordens baseado no estado do mercado"""
        pass
    
    def should_act(self) -> bool:
        """Decide se deve agir neste step"""
        return random.random() < self.trader_config.order_frequency
    
    def get_order_size(self) -> float:
        """Retorna tamanho de ordem baseado na config"""
        size = abs(random.gauss(
            self.trader_config.order_size_mean,
            self.trader_config.order_size_std
        ))
        return max(self.asset_config.min_order_size, size)
    
    def update_position(self, size: float, price: float, is_buy: bool):
        """Atualiza posição após execução"""
        if is_buy:
            self.state.position += size
            self.state.cash -= size * price
        else:
            self.state.position -= size
            self.state.cash += size * price
        self.state.orders_filled += 1
    
    def cancel_all_orders(self, book: 'OrderBook'):
        """Cancela todas as ordens ativas"""
        for order in self.active_orders:
            if order.is_active:
                book.cancel_order(order.id)
                self.state.orders_cancelled += 1
        self.active_orders = []


class NoiseTrader(BaseTrader):
    """
    Noise Trader (Liquidity Trader)
    - Ordens aleatórias sem informação
    - Representa traders que precisam de liquidez
    - Base de liquidez do mercado
    """
    
    @property
    def trader_type(self) -> TraderType:
        return TraderType.NOISE
    
    def generate_orders(self, book: 'OrderBook') -> List[Order]:
        if not self.should_act():
            return []
        
        orders = []
        
        # Decide tipo de ordem
        action = random.random()
        
        if action < 0.4:
            # Market order
            side = OrderSide.BID if random.random() > 0.5 else OrderSide.ASK
            size = self.get_order_size()
            
            order = Order.market_order(
                side=side,
                size=size,
                trader_id=self.id
            )
            orders.append(order)
            
        elif action < 0.85:
            # Limit order próximo ao spread
            side = OrderSide.BID if random.random() > 0.5 else OrderSide.ASK
            size = self.get_order_size()
            
            mid = book.mid_price
            spread = book.spread or (mid * 0.001)
            offset = random.uniform(0, spread * 2)
            
            if side == OrderSide.BID:
                price = mid - offset
            else:
                price = mid + offset
            
            order = Order.limit_order(
                side=side,
                price=price,
                size=size,
                trader_id=self.id
            )
            orders.append(order)
        
        # else: não faz nada (15% das vezes)
        
        self.active_orders.extend(orders)
        self.state.orders_placed += len(orders)
        return orders


class MarketMaker(BaseTrader):
    """
    Market Maker
    - Fornece liquidez dos dois lados
    - Lucra com o spread
    - Gestão de inventário (evita posição grande)
    """
    
    def __init__(self, config: AssetConfig, trader_config: Optional[TraderConfig] = None,
                 spread_multiplier: float = 1.0, inventory_limit: float = 50.0):
        super().__init__(config, trader_config)
        self.spread_multiplier = spread_multiplier
        self.inventory_limit = inventory_limit
        self.base_spread = config.spread_config.base_spread_bps / 10000
    
    @property
    def trader_type(self) -> TraderType:
        return TraderType.MARKET_MAKER
    
    def generate_orders(self, book: 'OrderBook') -> List[Order]:
        orders = []
        mid = book.mid_price
        
        # Calcula spread baseado na posição (inventory management)
        inventory_skew = self.state.position / self.inventory_limit
        
        # Spread base ajustado pelo inventário
        half_spread = (mid * self.base_spread * self.spread_multiplier) / 2
        
        # Skew de preço baseado na posição
        # Se long demais, baixa bid e ask para vender
        # Se short demais, aumenta bid e ask para comprar
        price_skew = inventory_skew * half_spread * 0.5
        
        bid_price = mid - half_spread - price_skew
        ask_price = mid + half_spread - price_skew
        
        size = self.get_order_size()
        
        # Cancela ordens antigas antes de colocar novas
        for order in self.active_orders[:]:
            if order.is_active:
                order.cancel()
                self.state.orders_cancelled += 1
        self.active_orders.clear()
        
        # Só coloca bid se não estiver muito long
        if self.state.position < self.inventory_limit:
            bid_order = Order.limit_order(
                side=OrderSide.BID,
                price=bid_price,
                size=size,
                trader_id=self.id
            )
            orders.append(bid_order)
        
        # Só coloca ask se não estiver muito short
        if self.state.position > -self.inventory_limit:
            ask_order = Order.limit_order(
                side=OrderSide.ASK,
                price=ask_price,
                size=size,
                trader_id=self.id
            )
            orders.append(ask_order)
        
        self.active_orders.extend(orders)
        self.state.orders_placed += len(orders)
        return orders


class InformedTrader(BaseTrader):
    """
    Informed Trader
    - Tem "informação" sobre direção do preço
    - Age com base em sinais
    - Mais agressivo quando tem convicção
    """
    
    def __init__(self, config: AssetConfig, trader_config: Optional[TraderConfig] = None,
                 signal_strength: float = 0.6, conviction_threshold: float = 0.3):
        super().__init__(config, trader_config)
        self.signal_strength = signal_strength
        self.conviction_threshold = conviction_threshold
        self._current_signal: float = 0.0  # -1 a 1 (bearish a bullish)
    
    @property
    def trader_type(self) -> TraderType:
        return TraderType.INFORMED
    
    def update_signal(self, book: 'OrderBook'):
        """Atualiza sinal baseado em 'informação'"""
        # Simula recebimento de informação
        # Na prática, seria baseado em análise real
        
        # Mean reversion: se preço subiu muito, espera cair
        if len(book.trades) > 10:
            recent_trades = list(book.trades)[:10]
            prices = [t.price for t in recent_trades]
            avg_price = sum(prices) / len(prices)
            current = book.current_price
            
            if current > avg_price * 1.01:
                self._current_signal = -self.signal_strength  # Bearish
            elif current < avg_price * 0.99:
                self._current_signal = self.signal_strength   # Bullish
            else:
                self._current_signal *= 0.95  # Decay
        else:
            # Sem dados suficientes, sinal aleatório fraco
            self._current_signal = random.uniform(-0.2, 0.2)
    
    def generate_orders(self, book: 'OrderBook') -> List[Order]:
        if not self.should_act():
            return []
        
        self.update_signal(book)
        
        # Só age se tiver convicção suficiente
        if abs(self._current_signal) < self.conviction_threshold:
            return []
        
        orders = []
        
        # Tamanho proporcional à convicção
        base_size = self.get_order_size()
        size = base_size * (abs(self._current_signal) / self.signal_strength)
        size = max(self.asset_config.min_order_size, size)
        
        # Direção baseada no sinal
        if self._current_signal > 0:
            side = OrderSide.BID
        else:
            side = OrderSide.ASK
        
        # Se convicção alta, market order; senão, limit
        if abs(self._current_signal) > self.signal_strength * 0.8:
            order = Order.market_order(side=side, size=size, trader_id=self.id)
        else:
            mid = book.mid_price
            # Limit order agressivo
            if side == OrderSide.BID:
                price = mid - book.spread * 0.1
            else:
                price = mid + book.spread * 0.1
            order = Order.limit_order(side=side, price=price, size=size, trader_id=self.id)
        
        orders.append(order)
        self.active_orders.extend(orders)
        self.state.orders_placed += len(orders)
        return orders


class InstitutionalTrader(BaseTrader):
    """
    Institutional Trader
    - Ordens grandes
    - Usa algoritmos (TWAP, VWAP, Iceberg)
    - Minimiza market impact
    """
    
    def __init__(self, config: AssetConfig, trader_config: Optional[TraderConfig] = None,
                 target_size: float = 100.0, slices: int = 10):
        super().__init__(config, trader_config)
        self.target_size = target_size
        self.slices = slices
        self.remaining_size = 0.0
        self.side: Optional[OrderSide] = None
        self._slice_count = 0
    
    @property
    def trader_type(self) -> TraderType:
        return TraderType.INSTITUTIONAL
    
    def start_execution(self, side: OrderSide, total_size: float):
        """Inicia execução de ordem grande"""
        self.side = side
        self.remaining_size = total_size
        self._slice_count = 0
    
    def generate_orders(self, book: 'OrderBook') -> List[Order]:
        if not self.should_act():
            return []
        
        orders = []
        
        # Se não tem execução ativa, decide se inicia uma
        if self.remaining_size <= 0:
            if random.random() < 0.05:  # 5% chance de iniciar
                side = OrderSide.BID if random.random() > 0.5 else OrderSide.ASK
                size = self.target_size * random.uniform(0.5, 1.5)
                self.start_execution(side, size)
            else:
                return []
        
        # TWAP: divide em slices ao longo do tempo
        slice_size = self.remaining_size / max(1, self.slices - self._slice_count)
        slice_size = min(slice_size, self.remaining_size)
        slice_size = max(self.asset_config.min_order_size, slice_size)
        
        # Usa iceberg para não mostrar toda a ordem
        visible_size = slice_size * 0.2  # Só mostra 20%
        
        mid = book.mid_price
        spread = book.spread or (mid * 0.001)
        
        if self.side == OrderSide.BID:
            # Preço passivo para minimizar impact
            price = mid - spread * 0.3
        else:
            price = mid + spread * 0.3
        
        order = Order.iceberg_order(
            side=self.side,
            price=price,
            total_size=slice_size,
            visible_size=visible_size,
            trader_id=self.id
        )
        
        orders.append(order)
        self.remaining_size -= slice_size
        self._slice_count += 1
        
        self.active_orders.extend(orders)
        self.state.orders_placed += len(orders)
        return orders


class TraderFactory:
    """Factory para criar traders"""
    
    @staticmethod
    def create(trader_type: TraderType, config: AssetConfig, 
               trader_config: Optional[TraderConfig] = None, **kwargs) -> BaseTrader:
        
        traders = {
            TraderType.NOISE: NoiseTrader,
            TraderType.MARKET_MAKER: MarketMaker,
            TraderType.INFORMED: InformedTrader,
            TraderType.INSTITUTIONAL: InstitutionalTrader,
        }
        
        trader_class = traders.get(trader_type)
        if trader_class is None:
            raise ValueError(f"Tipo de trader não suportado: {trader_type}")
        
        return trader_class(config, trader_config, **kwargs)
    
    @staticmethod
    def create_market_participants(config: AssetConfig) -> List[BaseTrader]:
        """Cria conjunto de participantes baseado na config do ativo"""
        traders = []
        agent_config = config.agent_config
        
        # Noise traders
        for _ in range(agent_config.get("noise_traders", 10)):
            traders.append(NoiseTrader(config))
        
        # Market makers
        for i in range(agent_config.get("market_makers", 2)):
            mm_config = TraderConfig(
                order_size_mean=config.liquidity_config.avg_order_size,
                order_frequency=0.9  # MMs agem quase sempre
            )
            traders.append(MarketMaker(config, mm_config, spread_multiplier=1.0 + i*0.1))
        
        # Informed traders
        for _ in range(agent_config.get("informed_traders", 3)):
            traders.append(InformedTrader(config))
        
        # Institutional
        for _ in range(agent_config.get("institutional", 1)):
            traders.append(InstitutionalTrader(config))
        
        return traders
