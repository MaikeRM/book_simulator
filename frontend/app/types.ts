// Basic types
type float = number;
type int = number;

export interface Order {
    price: float;
    size: float;
    side: 'bid' | 'ask';
    id: string; // Changed from float to string as per backend update
    user_order?: boolean;
}

export interface Trade {
    price: float;
    size: float;
    side: 'buy' | 'sell';
    time: string;
}

export interface MarketStats {
    volume: float;
    trades: int;
    high: float;
    low: float;
    current_price: float;
}

export interface OrderBookState {
    bids: Order[];
    asks: Order[];
    current_price: float;
    spread: float;
}

export interface UserOrder {
    id: string;
    side: 'buy' | 'sell';
    size: float;
    order_type: 'market' | 'limit';
    price?: float;
    avg_fill_price: float;
    filled_size: float;
    status: 'filled' | 'partial' | 'open' | 'cancelled' | 'rejected';
    slippage: float;
    slippage_pct: float;
    timestamp: string;
}

export interface UserPosition {
    size: float;
    side: 'long' | 'short' | 'flat';
    avg_entry_price: float;
    current_price: float;
    realized_pnl: float;
    unrealized_pnl: float;
    total_pnl: float;
    total_bought: float;
    total_sold: float;
    total_volume: float;
    num_trades: int;
}

export interface MarketImpactEstimate {
    side: string;
    size: float;
    estimated_avg_price: float;
    estimated_slippage: float;
    estimated_slippage_pct: float;
    price_impact: float;
    price_impact_pct: float;
    total_cost: float;
    levels_consumed: int;
    can_fill: boolean;
    available_liquidity: float;
    warning?: string;
    current_spread?: float;
}

export interface Trader {
    id: string;
    type: 'noise' | 'market_maker' | 'informed' | 'institutional' | 'retail';
    position: float;
    pnl: float;
    orders_placed: int;
    orders_filled: int;
}

export interface AgentActivity {
    trader_id: string;
    trader_type: 'noise' | 'market_maker' | 'informed' | 'institutional' | 'retail' | 'user' | 'api' | 'unknown';
    action: 'order' | 'trade' | 'cancel';
    order_type?: 'market' | 'limit';
    side: 'buy' | 'sell';
    price: float | null;
    size: float;
    timestamp: string;
    // Trade-specific fields (when action === 'trade')
    buyer_id?: string;
    buyer_type?: 'noise' | 'market_maker' | 'informed' | 'institutional' | 'retail' | 'user' | 'api' | 'unknown';
    seller_id?: string;
    seller_type?: 'noise' | 'market_maker' | 'informed' | 'institutional' | 'retail' | 'user' | 'api' | 'unknown';
}

export interface FullState {
    orderbook: OrderBookState;
    trades: Trade[];
    stats: MarketStats;
    price_history: float[];
    config: any;
    traders?: Trader[];
    agent_activities?: AgentActivity[];
    user_position?: UserPosition;
    user_open_orders?: Order[];
}
