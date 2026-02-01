"""
Matching Engine - Motor de casamento de ordens
Separado do OrderBook para maior modularidade
"""
from typing import List, Optional, Tuple
from collections import deque

from .order import Order, OrderSide, OrderType, OrderStatus
from .trade import Trade
from .asset_config import AssetConfig


class MatchingEngine:
    """
    Motor de casamento de ordens com price-time priority.
    Responsável por executar ordens contra o book.
    """
    
    def __init__(self, config: AssetConfig):
        self.config = config
        self.trades: deque = deque(maxlen=1000)
    
    def match(self, incoming: Order, book_side: List[Order]) -> Tuple[List[Trade], List[Order]]:
        """
        Tenta casar uma ordem incoming contra um lado do book.
        
        Args:
            incoming: Ordem que está entrando
            book_side: Lista de ordens do lado oposto (asks para buy, bids para sell)
        
        Returns:
            Tuple[trades executados, ordens restantes no book]
        """
        trades = []
        remaining_book = []
        
        for resting in book_side:
            if not resting.is_active:
                continue
            
            if incoming.remaining_size <= 0:
                remaining_book.append(resting)
                continue
            
            # Verifica se os preços casam
            if not self._prices_cross(incoming, resting):
                remaining_book.append(resting)
                continue
            
            # Executa o match
            trade = self._execute_match(incoming, resting)
            if trade:
                trades.append(trade)
                self.trades.appendleft(trade)
            
            # Mantém ordem parcialmente executada no book
            if resting.is_active and resting.remaining_size > 0:
                remaining_book.append(resting)
        
        return trades, remaining_book
    
    def _prices_cross(self, incoming: Order, resting: Order) -> bool:
        """Verifica se os preços das ordens se cruzam"""
        # Market orders sempre cruzam
        if incoming.order_type == OrderType.MARKET:
            return True
        
        if incoming.price is None or resting.price is None:
            return False
        
        if incoming.side == OrderSide.BID:
            # Buy: incoming.price >= resting.price (ask)
            return incoming.price >= resting.price
        else:
            # Sell: incoming.price <= resting.price (bid)
            return incoming.price <= resting.price
    
    def _execute_match(self, incoming: Order, resting: Order) -> Optional[Trade]:
        """Executa o match entre duas ordens"""
        exec_size = min(incoming.remaining_size, resting.remaining_size)
        
        if exec_size <= 0:
            return None
        
        # Preço é sempre o da ordem resting (maker)
        exec_price = resting.price
        
        # Atualiza as ordens
        incoming.fill(exec_size, exec_price)
        resting.fill(exec_size, exec_price)
        
        # Cria o trade
        return Trade(
            price=exec_price,
            size=exec_size,
            side=incoming.side,
            maker_order_id=resting.id,
            taker_order_id=incoming.id,
            maker_id=resting.trader_id,
            taker_id=incoming.trader_id
        )
    
    def validate_order(self, order: Order) -> Tuple[bool, str]:
        """Valida uma ordem antes de processar"""
        # Tamanho mínimo
        if order.size < self.config.min_order_size:
            return False, f"Tamanho mínimo: {self.config.min_order_size}"
        
        # Tamanho máximo
        if order.size > self.config.max_order_size:
            return False, f"Tamanho máximo: {self.config.max_order_size}"
        
        # Preço para limit orders
        if order.order_type == OrderType.LIMIT and order.price is None:
            return False, "Limit order requer preço"
        
        return True, "OK"
