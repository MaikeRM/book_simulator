'use client';

import React from 'react';
import { AgentActivity } from '../types';
import { 
    Activity,
    TrendingUp,
    TrendingDown,
    Zap,
    Target,
    Shuffle,
    Brain,
    Building2,
    Landmark,
    ArrowRight
} from 'lucide-react';

interface AgentTimesAndTradesProps {
    activities: AgentActivity[];
}

const traderTypeConfig: Record<string, { 
    color: string; 
    icon: React.ReactNode;
    label: string;
}> = {
    noise: { 
        color: '#F59E0B', 
        icon: <Shuffle size={12} />,
        label: 'NOISE'
    },
    market_maker: { 
        color: '#10B981', 
        icon: <Building2 size={12} />,
        label: 'MM'
    },
    informed: { 
        color: '#8B5CF6', 
        icon: <Brain size={12} />,
        label: 'INFO'
    },
    institutional: { 
        color: '#3B82F6', 
        icon: <Landmark size={12} />,
        label: 'INST'
    },
    retail: { 
        color: '#EC4899', 
        icon: <Target size={12} />,
        label: 'RETAIL'
    },
    user: {
        color: '#FCD535',
        icon: <Target size={12} />,
        label: 'YOU'
    },
    api: {
        color: '#06B6D4',
        icon: <Activity size={12} />,
        label: 'API'
    },
    unknown: {
        color: '#6B7280',
        icon: <Activity size={12} />,
        label: '???'
    },
};

function TraderBadge({ type, id }: { type: string; id?: string }) {
    const config = traderTypeConfig[type] || traderTypeConfig.unknown;
    const shortId = id ? (id.split('_')[1] || id.slice(-4)) : '';
    
    return (
        <div 
            className="flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] min-w-[50px] justify-center"
            style={{ backgroundColor: `${config.color}20`, color: config.color }}
            title={id}
        >
            {config.icon}
            <span>{config.label}</span>
        </div>
    );
}

function ActivityRow({ activity, index }: { activity: AgentActivity; index: number }) {
    const isTrade = activity.action === 'trade';
    const isMarket = activity.order_type === 'market';
    const isBuy = activity.side === 'buy';
    
    // Parse timestamp to show only time
    const time = new Date(activity.timestamp).toLocaleTimeString('en-US', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    
    // For trades, show buyer → seller format
    if (isTrade && activity.buyer_type && activity.seller_type) {
        return (
            <div 
                className={`flex items-center gap-2 py-2 px-2 text-[11px] font-mono border-b border-white/5 transition-all
                    ${index === 0 ? 'animate-pulse bg-[#FCD535]/10' : 'hover:bg-white/5'}
                `}
            >
                {/* Time */}
                <span className="text-white/40 w-14 flex-shrink-0">{time}</span>
                
                {/* Trade Icon */}
                <div className="flex items-center gap-1 w-12 flex-shrink-0">
                    <Zap size={12} className="text-[#FCD535]" />
                    <span className="text-[#FCD535] font-semibold">FILL</span>
                </div>
                
                {/* Buyer Badge */}
                <div className="flex items-center gap-1">
                    <TrendingUp size={10} className="text-[#0ECB81]" />
                    <TraderBadge type={activity.buyer_type} id={activity.buyer_id} />
                </div>
                
                {/* Arrow */}
                <ArrowRight size={12} className="text-white/30 flex-shrink-0" />
                
                {/* Seller Badge */}
                <div className="flex items-center gap-1">
                    <TrendingDown size={10} className="text-[#F6465D]" />
                    <TraderBadge type={activity.seller_type} id={activity.seller_id} />
                </div>
                
                {/* Price */}
                <span className="text-white/80 w-20 text-right flex-shrink-0 ml-auto">
                    {activity.price?.toFixed(2)}
                </span>
                
                {/* Size */}
                <span className="text-white/60 w-16 text-right flex-shrink-0">
                    {activity.size.toFixed(4)}
                </span>
            </div>
        );
    }
    
    // For orders (non-trade activities)
    const config = traderTypeConfig[activity.trader_type] || traderTypeConfig.unknown;
    
    return (
        <div 
            className={`flex items-center gap-2 py-1.5 px-2 text-[11px] font-mono border-b border-white/5 transition-all
                ${index === 0 ? 'animate-pulse bg-white/5' : 'hover:bg-white/5'}
            `}
        >
            {/* Time */}
            <span className="text-white/40 w-14 flex-shrink-0">{time}</span>
            
            {/* Action */}
            <div className="flex items-center gap-1 w-12 flex-shrink-0">
                {isMarket ? (
                    <Activity size={12} className="text-white/60" />
                ) : (
                    <Target size={12} className="text-white/40" />
                )}
                <span className="text-white/60">
                    {isMarket ? 'MKT' : 'LMT'}
                </span>
            </div>
            
            {/* Trader Badge */}
            <TraderBadge type={activity.trader_type} id={activity.trader_id} />
            
            {/* Side */}
            <div className={`flex items-center gap-1 w-10 flex-shrink-0 ${
                isBuy ? 'text-[#0ECB81]' : 'text-[#F6465D]'
            }`}>
                {isBuy ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
                <span className="font-semibold">{isBuy ? 'B' : 'S'}</span>
            </div>
            
            {/* Price */}
            <span className={`w-20 text-right flex-shrink-0 ml-auto ${
                activity.price ? 'text-white/80' : 'text-white/40'
            }`}>
                {activity.price ? activity.price.toFixed(2) : 'MKT'}
            </span>
            
            {/* Size */}
            <span className="text-white/60 w-16 text-right flex-shrink-0">
                {activity.size.toFixed(4)}
            </span>
        </div>
    );
}

export default function AgentTimesAndTrades({ activities }: AgentTimesAndTradesProps) {
    return (
        <div className="glass-panel h-full flex flex-col overflow-hidden">
            {/* Header */}
            <div className="flex items-center justify-between px-3 py-2 border-b border-white/10">
                <div className="flex items-center gap-2">
                    <Activity className="text-[#FCD535]" size={16} />
                    <h3 className="text-sm font-semibold text-white">Agent Activity</h3>
                    <span className="text-[10px] text-white/40">Times & Trades</span>
                </div>
                <div className="flex items-center gap-2 text-[10px]">
                    <span className="flex items-center gap-1 text-[#0ECB81]">
                        <TrendingUp size={10} /> Buy
                    </span>
                    <span className="flex items-center gap-1 text-[#F6465D]">
                        <TrendingDown size={10} /> Sell
                    </span>
                    <span className="flex items-center gap-1 text-[#FCD535]">
                        <Zap size={10} /> Fill
                    </span>
                </div>
            </div>
            
            {/* Column Headers */}
            <div className="flex items-center gap-2 py-1 px-2 text-[10px] text-white/40 border-b border-white/10 bg-white/5">
                <span className="w-14">TIME</span>
                <span className="w-12">ACTION</span>
                <span className="flex-1 text-center">BUYER → SELLER</span>
                <span className="w-20 text-right">PRICE</span>
                <span className="w-16 text-right">SIZE</span>
            </div>
            
            {/* Activity List */}
            <div className="flex-1 overflow-y-auto custom-scrollbar">
                {activities.length === 0 ? (
                    <div className="flex items-center justify-center h-full text-white/30 text-sm">
                        Waiting for agent activity...
                    </div>
                ) : (
                    activities.map((activity, index) => (
                        <ActivityRow 
                            key={`${activity.timestamp}-${activity.trader_id}-${index}`} 
                            activity={activity} 
                            index={index}
                        />
                    ))
                )}
            </div>
            
            {/* Footer Stats */}
            <div className="flex items-center justify-between px-3 py-1.5 border-t border-white/10 text-[10px] bg-white/5">
                <span className="text-white/40">
                    {activities.length} activities
                </span>
                <div className="flex gap-3">
                    <span className="text-[#0ECB81]">
                        {activities.filter(a => a.side === 'buy').length} buys
                    </span>
                    <span className="text-[#F6465D]">
                        {activities.filter(a => a.side === 'sell').length} sells
                    </span>
                    <span className="text-[#FCD535]">
                        {activities.filter(a => a.action === 'trade').length} fills
                    </span>
                </div>
            </div>
        </div>
    );
}
