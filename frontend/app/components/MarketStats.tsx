'use client';

import { MarketStats as StatsType } from '../types';

interface MarketStatsProps {
  stats: StatsType;
  spread: number;
}

export default function MarketStats({ stats, spread }: MarketStatsProps) {
  // Helper to safely format numbers
  const formatPrice = (value: number | null | undefined) => {
    return value != null ? value.toFixed(2) : '—';
  };
  
  return (
    <div className="glass-panel px-6 py-4 flex items-center justify-between w-full mb-4">
       <div className="flex items-center gap-8">
          <div>
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
               BTC/USDT 
               <span className="text-xs bg-[#2B3139] px-2 py-0.5 rounded text-gray-400 font-normal">Perpetual</span>
            </h1>
            <p className="text-[#0ECB81] text-2xl font-mono font-bold mt-1">
               {formatPrice(stats.current_price)}
            </p>
          </div>

          <div className="flex gap-8 text-xs">
             <div>
                <span className="text-gray-500 block mb-1">24h High</span>
                <span className="text-white font-mono">{formatPrice(stats.high)}</span>
             </div>
             <div>
                <span className="text-gray-500 block mb-1">24h Low</span>
                <span className="text-white font-mono">{formatPrice(stats.low)}</span>
             </div>
             <div>
                <span className="text-gray-500 block mb-1">24h Volume</span>
                <span className="text-white font-mono">{formatPrice(stats.volume)}</span>
             </div>
             <div>
                <span className="text-gray-500 block mb-1">Spread</span>
                <span className="text-white font-mono">{formatPrice(spread)}</span>
             </div>
          </div>
       </div>
    </div>
  );
}

