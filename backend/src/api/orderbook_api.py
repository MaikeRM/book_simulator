"""
Order Book Simulator API
Real-time WebSocket API with trader monitoring
"""
import asyncio
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
from datetime import datetime

from src.core import (
    MarketEngine, AssetPresets, AssetConfig,
    Order, OrderSide, OrderType, OrderStatus
)

app = FastAPI(title="Order Book Simulator API")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
engine: Optional[MarketEngine] = None
connected_clients: List[WebSocket] = []
simulation_task: Optional[asyncio.Task] = None
speed = 0.5  # seconds between steps
is_running = False

# Agent activities log (Times & Trades style)
from collections import deque
agent_activities: deque = deque(maxlen=100)

# User trading state
class UserPosition:
    def __init__(self):
        self.size = 0.0
        self.avg_entry_price = 0.0
        self.realized_pnl = 0.0
        self.total_bought = 0.0
        self.total_sold = 0.0
        self.num_trades = 0
        
    def update(self, trade_price: float, trade_size: float, is_buy: bool):
        if is_buy:
            # Buying
            total_cost = self.size * self.avg_entry_price + trade_size * trade_price
            self.size += trade_size
            if self.size != 0:
                self.avg_entry_price = total_cost / self.size
            self.total_bought += trade_size * trade_price
        else:
            # Selling
            if self.size > 0:
                # Realize PnL on sold portion
                self.realized_pnl += trade_size * (trade_price - self.avg_entry_price)
            self.size -= trade_size
            self.total_sold += trade_size * trade_price
        self.num_trades += 1
    
    def get_unrealized_pnl(self, current_price: float) -> float:
        if self.size == 0:
            return 0.0
        return self.size * (current_price - self.avg_entry_price)
    
    def to_dict(self, current_price: float) -> Dict[str, Any]:
        unrealized = self.get_unrealized_pnl(current_price)
        return {
            "size": abs(self.size),
            "side": "long" if self.size > 0 else ("short" if self.size < 0 else "flat"),
            "avg_entry_price": self.avg_entry_price,
            "current_price": current_price,
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": unrealized,
            "total_pnl": self.realized_pnl + unrealized,
            "total_bought": self.total_bought,
            "total_sold": self.total_sold,
            "total_volume": self.total_bought + self.total_sold,
            "num_trades": self.num_trades
        }
    
    def reset(self):
        self.__init__()

user_position = UserPosition()
user_orders: List[Dict[str, Any]] = []
user_open_orders: Dict[str, Order] = {}


class OrderRequest(BaseModel):
    side: str  # 'buy' or 'sell'
    size: float
    order_type: str  # 'market' or 'limit'
    price: Optional[float] = None


def get_state_dict() -> Dict[str, Any]:
    """Get current state for WebSocket broadcast"""
    if engine is None:
        return {}
    
    book = engine.book
    current_price = book.current_price
    
    # Get active bids and asks
    bids = [
        {"price": o.price, "size": o.size, "id": str(o.id)}
        for o in book.bids if o.is_active
    ][:20]
    
    asks = [
        {"price": o.price, "size": o.size, "id": str(o.id)}
        for o in book.asks if o.is_active
    ][:20]
    
    # Mark user orders in the book
    for bid in bids:
        if bid["id"] in user_open_orders:
            bid["user_order"] = True
    for ask in asks:
        if ask["id"] in user_open_orders:
            ask["user_order"] = True
    
    # Recent trades (most recent first)
    trades = [
        {
            "price": t.price,
            "size": t.size,
            "side": "buy" if t.side.value == "bid" else "sell",
            "time": t.timestamp.isoformat()
        }
        for t in list(engine.trade_history)[-20:][::-1]
    ]
    
    # Price history
    price_history = list(engine.price_history)
    
    # Stats
    stats = {
        "volume": engine.stats.total_volume,
        "trades": engine.stats.total_trades,
        "high": engine.stats.high,
        "low": engine.stats.low,
        "current_price": current_price
    }
    
    # Trader summary - key for monitoring agents!
    traders_summary = engine.get_trader_summary()
    
    # User position and orders
    user_open_list = [
        {
            "id": str(o.id),
            "side": "bid" if o.side == OrderSide.BID else "ask",
            "price": o.price,
            "size": o.remaining_size,
            "user_order": True
        }
        for o in user_open_orders.values() if o.is_active
    ]
    
    return {
        "orderbook": {
            "bids": bids,
            "asks": asks,
            "current_price": current_price,
            "spread": book.spread or 0
        },
        "trades": trades,
        "stats": stats,
        "price_history": price_history,
        "traders": traders_summary,
        "agent_activities": list(agent_activities)[:50],  # Times & Trades for agents
        "user_position": user_position.to_dict(current_price),
        "user_open_orders": user_open_list,
        "config": {
            "speed": speed,
            "symbol": engine.config.symbol
        }
    }


async def broadcast_state():
    """Broadcast state to all connected clients"""
    if not connected_clients:
        return
    
    state = get_state_dict()
    message = json.dumps({"type": "update", "data": state})
    
    # Remove disconnected clients
    disconnected = []
    for client in connected_clients:
        try:
            await client.send_text(message)
        except:
            disconnected.append(client)
    
    for client in disconnected:
        if client in connected_clients:
            connected_clients.remove(client)


async def simulation_loop():
    """Main simulation loop"""
    global is_running
    is_running = True
    
    while is_running:
        if engine is not None:
            # Check user limit orders for fills
            check_user_order_fills()
            
            # Run simulation step and capture activities
            step_result = run_step_with_activities()
            
            # Check again after step
            check_user_order_fills()
            
            # Broadcast to all clients
            await broadcast_state()
        
        await asyncio.sleep(speed)


def run_step_with_activities():
    """Run a simulation step and capture trader activities"""
    if engine is None:
        return {}
    
    engine.state.step += 1
    engine.state.timestamp = datetime.now()
    
    step_trades = []
    step_orders = []
    
    # Each trader generates orders
    for trader in engine.traders:
        orders = trader.generate_orders(engine.book)
        for order in orders:
            # Log the activity
            activity = {
                "trader_id": trader.id,
                "trader_type": trader.trader_type.value,
                "action": "order",
                "order_type": order.order_type.value,
                "side": "buy" if order.side.value == "bid" else "sell",
                "price": order.price if order.order_type.value == "limit" else None,
                "size": order.size,
                "timestamp": datetime.now().isoformat()
            }
            agent_activities.appendleft(activity)
            
            # Add order to book
            trades = engine.book.add_order(order)
            step_trades.extend(trades)
            step_orders.append(order)
            
            # Update stats
            for trade in trades:
                engine.stats.update(trade)
                engine.trade_history.append(trade)
                
                # Get trader types for both sides
                def get_trader_type(trader_id: str) -> str:
                    for t in engine.traders:
                        if t.id == trader_id:
                            return t.trader_type.value
                    if trader_id == "user":
                        return "user"
                    if trader_id == "api":
                        return "api"
                    return "unknown"
                
                # Determine buyer and seller based on taker side
                if trade.side.value == "bid":  # Taker is buying
                    buyer_id = trade.taker_id
                    seller_id = trade.maker_id
                else:  # Taker is selling
                    buyer_id = trade.maker_id
                    seller_id = trade.taker_id
                
                buyer_type = get_trader_type(buyer_id) if buyer_id else "unknown"
                seller_type = get_trader_type(seller_id) if seller_id else "unknown"
                
                # Log trade activity with both sides
                trade_activity = {
                    "action": "trade",
                    "price": trade.price,
                    "size": trade.size,
                    "timestamp": trade.timestamp.isoformat(),
                    # Buyer info
                    "buyer_id": buyer_id,
                    "buyer_type": buyer_type,
                    # Seller info  
                    "seller_id": seller_id,
                    "seller_type": seller_type,
                    # Legacy fields for backwards compat
                    "trader_id": trader.id,
                    "trader_type": trader.trader_type.value,
                    "side": "buy" if trade.side.value == "bid" else "sell",
                }
                agent_activities.appendleft(trade_activity)
    
    # Update price
    if step_trades:
        current_price = step_trades[-1].price
    else:
        current_price = engine.book.mid_price
    
    engine.price_history.append(current_price)
    
    # Cleanup book
    max_orders = engine.config.liquidity_config.book_depth_levels * 5
    engine.book.bids = [o for o in engine.book.bids if o.is_active][:max_orders]
    engine.book.asks = [o for o in engine.book.asks if o.is_active][:max_orders]
    
    return {
        "step": engine.state.step,
        "trades": len(step_trades),
        "orders": len(step_orders)
    }


def check_user_order_fills():
    """Check if any user limit orders have been filled"""
    if engine is None:
        return
    
    to_remove = []
    for order_id, order in user_open_orders.items():
        if not order.is_active:
            to_remove.append(order_id)
            # Update user position
            is_buy = order.side == OrderSide.BID
            filled_size = order.filled_size
            if filled_size > 0:
                avg_price = order.price  # For limit orders
                user_position.update(avg_price, filled_size, is_buy)
    
    for order_id in to_remove:
        del user_open_orders[order_id]


def initialize_engine(symbol: str = "BTCUSD"):
    """Initialize or reinitialize the market engine"""
    global engine
    config = AssetPresets.get_by_symbol(symbol)
    if config is None:
        config = AssetPresets.bitcoin()
    engine = MarketEngine(config)


# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    global simulation_task
    
    await websocket.accept()
    connected_clients.append(websocket)
    
    # Initialize engine if needed
    if engine is None:
        initialize_engine()
    
    # Start simulation if not running
    if simulation_task is None or simulation_task.done():
        simulation_task = asyncio.create_task(simulation_loop())
    
    # Send initial state
    try:
        state = get_state_dict()
        await websocket.send_text(json.dumps({"type": "initial_state", "data": state}))
        
        while True:
            # Keep connection alive and handle commands
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except:
                pass
                
    except WebSocketDisconnect:
        if websocket in connected_clients:
            connected_clients.remove(websocket)


# REST API endpoints
@app.post("/api/reset")
async def reset_simulation(new_price: Optional[float] = None):
    """Reset the simulation"""
    global engine
    initialize_engine()
    user_position.reset()
    user_orders.clear()
    user_open_orders.clear()
    await broadcast_state()
    return {"status": "ok", "message": "Simulation reset"}


@app.post("/api/order/market")
async def place_market_order(side: str = Query(...), size: float = Query(...)):
    """Place a market order (affects book directly)"""
    if engine is None:
        raise HTTPException(status_code=400, detail="Engine not initialized")
    
    order_side = OrderSide.BID if side.lower() == "buy" else OrderSide.ASK
    order = Order.market_order(side=order_side, size=size, trader_id="api")
    trades = engine.book.add_order(order)
    
    for trade in trades:
        engine.stats.update(trade)
        engine.trade_history.append(trade)
    
    await broadcast_state()
    return {"status": "ok", "trades": len(trades)}


@app.post("/api/order/limit")
async def place_limit_order(side: str = Query(...), price: float = Query(...), size: float = Query(...)):
    """Place a limit order"""
    if engine is None:
        raise HTTPException(status_code=400, detail="Engine not initialized")
    
    order_side = OrderSide.BID if side.lower() in ["buy", "bid"] else OrderSide.ASK
    order = Order.limit_order(side=order_side, price=price, size=size, trader_id="api")
    trades = engine.book.add_order(order)
    
    for trade in trades:
        engine.stats.update(trade)
        engine.trade_history.append(trade)
    
    await broadcast_state()
    return {"status": "ok", "order_id": str(order.id), "trades": len(trades)}


# User trading endpoints
@app.post("/api/user/order")
async def place_user_order(request: OrderRequest):
    """Place an order for the user"""
    if engine is None:
        raise HTTPException(status_code=400, detail="Engine not initialized")
    
    is_buy = request.side.lower() == "buy"
    order_side = OrderSide.BID if is_buy else OrderSide.ASK
    
    if request.order_type == "market":
        order = Order.market_order(side=order_side, size=request.size, trader_id="user")
        trades = engine.book.add_order(order)
        
        # Calculate fill price
        if trades:
            total_value = sum(t.price * t.size for t in trades)
            total_size = sum(t.size for t in trades)
            avg_price = total_value / total_size if total_size > 0 else 0
            
            # Update user position
            user_position.update(avg_price, total_size, is_buy)
            
            # Add to trade history
            for trade in trades:
                engine.stats.update(trade)
                engine.trade_history.append(trade)
            
            await broadcast_state()
            
            return {
                "status": "filled",
                "order_id": str(order.id),
                "avg_price": avg_price,
                "filled_size": total_size,
                "trades": len(trades)
            }
        else:
            return {"status": "rejected", "message": "No liquidity"}
    
    else:  # Limit order
        if request.price is None:
            raise HTTPException(status_code=400, detail="Price required for limit orders")
        
        order = Order.limit_order(side=order_side, price=request.price, size=request.size, trader_id="user")
        trades = engine.book.add_order(order)
        
        # Handle immediate fills
        if trades:
            total_value = sum(t.price * t.size for t in trades)
            total_size = sum(t.size for t in trades)
            avg_price = total_value / total_size if total_size > 0 else 0
            user_position.update(avg_price, total_size, is_buy)
            
            for trade in trades:
                engine.stats.update(trade)
                engine.trade_history.append(trade)
        
        # Track remaining order
        if order.is_active and order.remaining_size > 0:
            user_open_orders[str(order.id)] = order
            await broadcast_state()
            return {
                "status": "partial" if trades else "open",
                "order_id": str(order.id),
                "filled_size": order.filled_size,
                "remaining_size": order.remaining_size
            }
        else:
            await broadcast_state()
            return {
                "status": "filled",
                "order_id": str(order.id),
                "avg_price": order.price,
                "filled_size": order.filled_size
            }


@app.get("/api/user/position")
async def get_user_position():
    """Get current user position"""
    if engine is None:
        return user_position.to_dict(0)
    return user_position.to_dict(engine.book.current_price)


@app.get("/api/user/orders")
async def get_user_orders():
    """Get all user orders"""
    return {
        "open": [
            {
                "id": str(o.id),
                "side": "buy" if o.side == OrderSide.BID else "sell",
                "price": o.price,
                "size": o.remaining_size,
                "original_size": o.size
            }
            for o in user_open_orders.values() if o.is_active
        ],
        "history": user_orders[-50:]
    }


@app.delete("/api/user/order/{order_id}")
async def cancel_user_order(order_id: str):
    """Cancel a user order"""
    if order_id in user_open_orders:
        order = user_open_orders[order_id]
        order.cancel()
        del user_open_orders[order_id]
        await broadcast_state()
        return {"status": "cancelled", "order_id": order_id}
    raise HTTPException(status_code=404, detail="Order not found")


@app.post("/api/user/close")
async def close_user_position():
    """Close user position with market order"""
    if engine is None:
        raise HTTPException(status_code=400, detail="Engine not initialized")
    
    if abs(user_position.size) < 0.0001:
        return {"status": "no_position"}
    
    # Market order to close
    is_long = user_position.size > 0
    size = abs(user_position.size)
    
    order_side = OrderSide.ASK if is_long else OrderSide.BID
    order = Order.market_order(side=order_side, size=size, trader_id="user")
    trades = engine.book.add_order(order)
    
    if trades:
        total_value = sum(t.price * t.size for t in trades)
        total_size = sum(t.size for t in trades)
        avg_price = total_value / total_size if total_size > 0 else 0
        
        user_position.update(avg_price, total_size, not is_long)
        
        for trade in trades:
            engine.stats.update(trade)
            engine.trade_history.append(trade)
        
        await broadcast_state()
        return {"status": "closed", "avg_price": avg_price, "size": total_size}
    
    return {"status": "failed", "message": "Could not close position"}


@app.post("/api/user/reset")
async def reset_user_position():
    """Reset user position and orders"""
    user_position.reset()
    user_open_orders.clear()
    user_orders.clear()
    await broadcast_state()
    return {"status": "ok"}


@app.get("/api/user/impact")
async def estimate_impact(side: str = Query(...), size: float = Query(...)):
    """Estimate market impact for an order"""
    if engine is None:
        raise HTTPException(status_code=400, detail="Engine not initialized")
    
    book = engine.book
    is_buy = side.lower() == "buy"
    
    # Get relevant side of book
    levels = book.asks if is_buy else book.bids
    levels = [l for l in levels if l.is_active]
    
    remaining = size
    total_cost = 0.0
    levels_consumed = 0
    
    for level in levels:
        if remaining <= 0:
            break
        fill = min(remaining, level.size)
        total_cost += fill * level.price
        remaining -= fill
        levels_consumed += 1
    
    filled_size = size - remaining
    if filled_size > 0:
        avg_price = total_cost / filled_size
        mid = book.mid_price
        slippage = abs(avg_price - mid)
        slippage_pct = (slippage / mid) * 100 if mid > 0 else 0
        
        return {
            "side": side,
            "size": size,
            "estimated_avg_price": avg_price,
            "estimated_slippage": slippage,
            "estimated_slippage_pct": slippage_pct,
            "price_impact": abs(avg_price - mid),
            "price_impact_pct": abs(avg_price - mid) / mid * 100 if mid > 0 else 0,
            "total_cost": total_cost,
            "levels_consumed": levels_consumed,
            "can_fill": remaining == 0,
            "available_liquidity": filled_size,
            "current_spread": book.spread
        }
    
    return {
        "side": side,
        "size": size,
        "can_fill": False,
        "available_liquidity": 0,
        "warning": "No liquidity available"
    }


@app.post("/api/config")
async def update_config(config: Dict[str, Any]):
    """Update simulation config"""
    global speed
    if "speed" in config:
        speed = max(0.1, min(5.0, config["speed"]))
    return {"status": "ok", "speed": speed}


@app.get("/api/traders")
async def get_traders():
    """Get trader summary - detailed view of all market agents"""
    if engine is None:
        return {"traders": []}
    return {"traders": engine.get_trader_summary()}


@app.get("/")
async def root():
    return {"message": "Order Book Simulator API", "status": "running"}
