const API_URL = 'http://localhost:8000/api';

export const api = {
    reset: async (newPrice?: number) => {
        const url = newPrice ? `${API_URL}/reset?new_price=${newPrice}` : `${API_URL}/reset`;
        const res = await fetch(url, { method: 'POST' });
        return res.json();
    },

    placeMarketOrder: async (side: 'buy' | 'sell', size: number) => {
        const res = await fetch(`${API_URL}/order/market?side=${side}&size=${size}`, { method: 'POST' });
        return res.json();
    },

    placeLimitOrder: async (side: 'bid' | 'ask', price: number, size: number) => {
        const res = await fetch(`${API_URL}/order/limit?side=${side}&price=${price}&size=${size}`, { method: 'POST' });
        return res.json();
    },

    // User Trading Endpoints
    placeUserOrder: async (order: { side: 'buy' | 'sell'; size: number; order_type: 'market' | 'limit'; price?: number }) => {
        const res = await fetch(`${API_URL}/user/order`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(order)
        });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Order failed');
        }
        return res.json();
    },

    estimateImpact: async (side: 'buy' | 'sell', size: number) => {
        const res = await fetch(`${API_URL}/user/impact?side=${side}&size=${size}`);
        if (!res.ok) throw new Error('Failed to estimate impact');
        return res.json();
    },

    getUserPosition: async () => {
        const res = await fetch(`${API_URL}/user/position`);
        return res.json();
    },

    getUserOrders: async () => {
        const res = await fetch(`${API_URL}/user/orders`);
        return res.json();
    },

    cancelUserOrder: async (orderId: string) => {
        const res = await fetch(`${API_URL}/user/order/${orderId}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('Failed to cancel order');
        return res.json();
    },

    closePosition: async () => {
        const res = await fetch(`${API_URL}/user/close`, { method: 'POST' });
        return res.json();
    },

    resetUserPosition: async () => {
        const res = await fetch(`${API_URL}/user/reset`, { method: 'POST' });
        return res.json();
    },

    updateConfig: async (config: { speed: number; volatility: number; initial_price: number }) => {
        const res = await fetch(`${API_URL}/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        return res.json();
    }
};
