'use client';

import React, { useMemo } from 'react';
import { Trader } from '../types';
import { 
    Users, 
    TrendingUp, 
    TrendingDown, 
    Bot, 
    Building2, 
    Shuffle,
    Brain,
    Landmark
} from 'lucide-react';

interface TradersMonitorProps {
    traders: Trader[];
}

const traderTypeConfig: Record<string, { 
    label: string; 
    color: string; 
    bgColor: string;
    icon: React.ReactNode;
    description: string;
}> = {
    noise: { 
        label: 'Noise Trader', 
        color: '#F59E0B', 
        bgColor: 'rgba(245, 158, 11, 0.15)',
        icon: <Shuffle size={14} />,
        description: 'Random liquidity provider'
    },
    market_maker: { 
        label: 'Market Maker', 
        color: '#10B981', 
        bgColor: 'rgba(16, 185, 129, 0.15)',
        icon: <Building2 size={14} />,
        description: 'Provides two-sided liquidity'
    },
    informed: { 
        label: 'Informed Trader', 
        color: '#8B5CF6', 
        bgColor: 'rgba(139, 92, 246, 0.15)',
        icon: <Brain size={14} />,
        description: 'Trades on signals'
    },
    institutional: { 
        label: 'Institutional', 
        color: '#3B82F6', 
        bgColor: 'rgba(59, 130, 246, 0.15)',
        icon: <Landmark size={14} />,
        description: 'Large order execution'
    },
    retail: { 
        label: 'Retail', 
        color: '#EC4899', 
        bgColor: 'rgba(236, 72, 153, 0.15)',
        icon: <Users size={14} />,
        description: 'Individual trader'
    },
};

function TraderCard({ trader }: { trader: Trader }) {
    const config = traderTypeConfig[trader.type] || traderTypeConfig.noise;
    const isProfit = trader.pnl >= 0;
    const isLong = trader.position > 0;
    const isShort = trader.position < 0;
    
    return (
        <div 
            className="p-3 rounded-lg border transition-all duration-200 hover:scale-[1.02]"
            style={{ 
                backgroundColor: config.bgColor,
                borderColor: `${config.color}40`
            }}
        >
            {/* Header */}
            <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                    <div 
                        className="p-1.5 rounded-md"
                        style={{ backgroundColor: `${config.color}30` }}
                    >
                        <span style={{ color: config.color }}>{config.icon}</span>
                    </div>
                    <div>
                        <p className="text-xs font-medium text-white/90">
                            {config.label}
                        </p>
                        <p className="text-[10px] text-white/40 font-mono">
                            {trader.id}
                        </p>
                    </div>
                </div>
                <div className={`flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full ${
                    isProfit ? 'bg-[#0ECB81]/20 text-[#0ECB81]' : 'bg-[#F6465D]/20 text-[#F6465D]'
                }`}>
                    {isProfit ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
                    {isProfit ? '+' : ''}{trader.pnl.toFixed(2)}
                </div>
            </div>
            
            {/* Stats */}
            <div className="grid grid-cols-3 gap-2 mt-3">
                <div className="text-center">
                    <p className="text-[10px] text-white/40 uppercase tracking-wider">Position</p>
                    <p className={`text-sm font-semibold ${
                        isLong ? 'text-[#0ECB81]' : isShort ? 'text-[#F6465D]' : 'text-white/60'
                    }`}>
                        {isLong ? '+' : ''}{trader.position.toFixed(2)}
                    </p>
                </div>
                <div className="text-center">
                    <p className="text-[10px] text-white/40 uppercase tracking-wider">Orders</p>
                    <p className="text-sm font-semibold text-white/80">
                        {trader.orders_placed}
                    </p>
                </div>
                <div className="text-center">
                    <p className="text-[10px] text-white/40 uppercase tracking-wider">Filled</p>
                    <p className="text-sm font-semibold text-white/80">
                        {trader.orders_filled}
                    </p>
                </div>
            </div>
        </div>
    );
}

function TraderTypeStats({ traders, type }: { traders: Trader[]; type: string }) {
    const typeTraders = traders.filter(t => t.type === type);
    const config = traderTypeConfig[type] || traderTypeConfig.noise;
    
    if (typeTraders.length === 0) return null;
    
    const totalPosition = typeTraders.reduce((sum, t) => sum + t.position, 0);
    const totalPnL = typeTraders.reduce((sum, t) => sum + t.pnl, 0);
    const totalOrders = typeTraders.reduce((sum, t) => sum + t.orders_placed, 0);
    const totalFilled = typeTraders.reduce((sum, t) => sum + t.orders_filled, 0);
    const isProfit = totalPnL >= 0;
    
    return (
        <div 
            className="flex items-center justify-between p-2 rounded-lg"
            style={{ backgroundColor: config.bgColor }}
        >
            <div className="flex items-center gap-2">
                <span style={{ color: config.color }}>{config.icon}</span>
                <span className="text-sm text-white/80">{config.label}</span>
                <span className="text-xs text-white/40">×{typeTraders.length}</span>
            </div>
            <div className="flex items-center gap-4 text-xs">
                <span className={totalPosition >= 0 ? 'text-[#0ECB81]' : 'text-[#F6465D]'}>
                    Pos: {totalPosition >= 0 ? '+' : ''}{totalPosition.toFixed(2)}
                </span>
                <span className={isProfit ? 'text-[#0ECB81]' : 'text-[#F6465D]'}>
                    PnL: {isProfit ? '+' : ''}{totalPnL.toFixed(2)}
                </span>
                <span className="text-white/50">
                    {totalFilled}/{totalOrders} fills
                </span>
            </div>
        </div>
    );
}

export default function TradersMonitor({ traders }: TradersMonitorProps) {
    const [viewMode, setViewMode] = React.useState<'summary' | 'detailed'>('summary');
    
    const sortedTraders = useMemo(() => {
        return [...traders].sort((a, b) => {
            // Sort by type first, then by PnL
            if (a.type !== b.type) {
                const typeOrder = ['market_maker', 'institutional', 'informed', 'noise', 'retail'];
                return typeOrder.indexOf(a.type) - typeOrder.indexOf(b.type);
            }
            return b.pnl - a.pnl;
        });
    }, [traders]);
    
    const traderTypes = useMemo(() => {
        return [...new Set(traders.map(t => t.type))];
    }, [traders]);
    
    const aggregateStats = useMemo(() => {
        const totalPnL = traders.reduce((sum, t) => sum + t.pnl, 0);
        const totalOrders = traders.reduce((sum, t) => sum + t.orders_placed, 0);
        const netPosition = traders.reduce((sum, t) => sum + t.position, 0);
        
        return { totalPnL, totalOrders, netPosition };
    }, [traders]);
    
    return (
        <div className="glass-panel p-4 h-full flex flex-col">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                    <Bot className="text-[#FCD535]" size={18} />
                    <h2 className="text-sm font-semibold text-white">Market Agents</h2>
                    <span className="text-xs text-white/40 ml-2">
                        {traders.length} active
                    </span>
                </div>
                <div className="flex gap-1">
                    <button
                        onClick={() => setViewMode('summary')}
                        className={`px-2 py-1 text-[10px] rounded transition-colors ${
                            viewMode === 'summary' 
                                ? 'bg-[#FCD535] text-black' 
                                : 'bg-white/10 text-white/60 hover:bg-white/20'
                        }`}
                    >
                        Summary
                    </button>
                    <button
                        onClick={() => setViewMode('detailed')}
                        className={`px-2 py-1 text-[10px] rounded transition-colors ${
                            viewMode === 'detailed' 
                                ? 'bg-[#FCD535] text-black' 
                                : 'bg-white/10 text-white/60 hover:bg-white/20'
                        }`}
                    >
                        Detailed
                    </button>
                </div>
            </div>
            
            {/* Aggregate Stats */}
            <div className="grid grid-cols-3 gap-3 mb-4">
                <div className="bg-white/5 rounded-lg p-3 text-center">
                    <p className="text-[10px] text-white/40 uppercase tracking-wider mb-1">Net Position</p>
                    <p className={`text-lg font-bold ${
                        aggregateStats.netPosition > 0 ? 'text-[#0ECB81]' : 
                        aggregateStats.netPosition < 0 ? 'text-[#F6465D]' : 'text-white/60'
                    }`}>
                        {aggregateStats.netPosition >= 0 ? '+' : ''}{aggregateStats.netPosition.toFixed(2)}
                    </p>
                </div>
                <div className="bg-white/5 rounded-lg p-3 text-center">
                    <p className="text-[10px] text-white/40 uppercase tracking-wider mb-1">Total PnL</p>
                    <p className={`text-lg font-bold ${
                        aggregateStats.totalPnL >= 0 ? 'text-[#0ECB81]' : 'text-[#F6465D]'
                    }`}>
                        {aggregateStats.totalPnL >= 0 ? '+' : ''}{aggregateStats.totalPnL.toFixed(2)}
                    </p>
                </div>
                <div className="bg-white/5 rounded-lg p-3 text-center">
                    <p className="text-[10px] text-white/40 uppercase tracking-wider mb-1">Total Orders</p>
                    <p className="text-lg font-bold text-white/80">
                        {aggregateStats.totalOrders}
                    </p>
                </div>
            </div>
            
            {/* Content */}
            <div className="flex-1 overflow-y-auto custom-scrollbar">
                {viewMode === 'summary' ? (
                    <div className="space-y-2">
                        {traderTypes.map(type => (
                            <TraderTypeStats key={type} traders={traders} type={type} />
                        ))}
                    </div>
                ) : (
                    <div className="grid gap-3 grid-cols-1 lg:grid-cols-2">
                        {sortedTraders.map(trader => (
                            <TraderCard key={trader.id} trader={trader} />
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
