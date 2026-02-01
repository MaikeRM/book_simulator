'use client';

import { UserPosition, Order } from '../types';
import { api } from '../services/api';

interface UserPositionProps {
    position: UserPosition | undefined;
    openOrders: Order[] | undefined;
}

export default function UserPositionPanel({ position, openOrders }: UserPositionProps) {
    if (!position) return null;

    const isLong = position.side === 'long';
    const isShort = position.side === 'short';
    const pnlColor = position.unrealized_pnl >= 0 ? 'text-[#0ECB81]' : 'text-[#F6465D]';
    const totalPnlColor = position.total_pnl >= 0 ? 'text-[#0ECB81]' : 'text-[#F6465D]';

    const handleClosePosition = async () => {
        try {
            await api.closePosition();
        } catch (e) {
            console.error(e);
        }
    };

    const handleReset = async () => {
        try {
            await api.resetUserPosition();
        } catch (e) {
            console.error(e);
        }
    };

    const handleCancelOrder = async (id: string) => {
        try {
            await api.cancelUserOrder(id);
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="glass-panel p-4 flex flex-col gap-4">
            <div className="flex justify-between items-center border-b border-gray-800 pb-2">
                <h3 className="text-sm font-bold text-gray-300">Position</h3>
                <div className="flex gap-2">
                    <button 
                        onClick={handleClosePosition}
                        disabled={position.side === 'flat'}
                        className="text-xs px-2 py-1 bg-[#2B3139] hover:bg-[#3B4149] rounded text-gray-300 disabled:opacity-50"
                    >
                        Close
                    </button>
                    <button 
                        onClick={handleReset}
                        className="text-xs px-2 py-1 bg-[#2B3139] hover:bg-[#3B4149] rounded text-gray-300"
                    >
                        Reset
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
                <div>
                    <span className="text-xs text-gray-500 block">Size (BTC)</span>
                    <span className={`text-lg font-mono font-bold ${isLong ? 'text-[#0ECB81]' : isShort ? 'text-[#F6465D]' : 'text-gray-300'}`}>
                        {position.size.toFixed(4)} <span className="text-xs">{position.side !== 'flat' && position.side.toUpperCase()}</span>
                    </span>
                </div>
                <div>
                    <span className="text-xs text-gray-500 block">Entry Price</span>
                    <span className="text-sm font-mono text-gray-300">
                        ${position.avg_entry_price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </span>
                </div>
                <div>
                    <span className="text-xs text-gray-500 block">PnL (Unrealized)</span>
                    <span className={`text-sm font-mono font-bold ${pnlColor}`}>
                        ${position.unrealized_pnl.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </span>
                </div>
                <div>
                    <span className="text-xs text-gray-500 block">Total PnL</span>
                    <span className={`text-sm font-mono font-bold ${totalPnlColor}`}>
                        ${position.total_pnl.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </span>
                </div>
            </div>
            
            {/* Open Orders Section */}
            {openOrders && openOrders.length > 0 && (
                <div className="mt-2 pt-2 border-t border-gray-800">
                    <h4 className="text-xs font-bold text-gray-400 mb-2">Open Orders ({openOrders.length})</h4>
                    <div className="space-y-1 max-h-32 overflow-y-auto custom-scrollbar">
                        {openOrders.map(order => (
                            <div key={order.id} className="flex justify-between items-center text-xs bg-[#1E2329] p-2 rounded">
                                <span className={order.side === 'bid' ? 'text-[#0ECB81]' : 'text-[#F6465D]'}>
                                    {order.side === 'bid' ? 'Buy' : 'Sell'} {order.size.toFixed(4)}
                                </span>
                                <span className="font-mono text-gray-300">@ {order.price.toLocaleString()}</span>
                                <button 
                                    onClick={() => handleCancelOrder(order.id)}
                                    className="text-gray-500 hover:text-white px-1"
                                >
                                    ✕
                                </button>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
