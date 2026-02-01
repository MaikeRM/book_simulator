'use client';

import { Trade } from '../types';

interface TradeHistoryProps {
  trades: Trade[];
}

export default function TradeHistory({ trades }: TradeHistoryProps) {
  return (
    <div className="glass-panel p-4 h-full flex flex-col">
       <h2 className="text-gray-400 text-sm font-semibold mb-3">Market Trades</h2>
       <div className="flex text-xs text-gray-500 mb-2 px-1">
         <span className="flex-1">Price</span>
         <span className="flex-1 text-right">Size</span>
         <span className="flex-1 text-right">Time</span>
       </div>
       <div className="flex-1 overflow-y-auto font-mono text-xs">
          {trades.map((trade, i) => (
            <div key={i} className="flex py-1 px-1 hover:bg-[#252a36]">
               <span className={`flex-1 ${trade.side === 'buy' ? 'text-[#0ECB81]' : 'text-[#F6465D]'}`}>
                 {trade.price.toFixed(2)}
               </span>
               <span className="flex-1 text-right text-white">
                 {trade.size.toFixed(4)}
               </span>
               <span className="flex-1 text-right text-gray-400">
                 {new Date(trade.time).toLocaleTimeString('en-US', {
                   hour12: false,
                   hour: '2-digit',
                   minute: '2-digit',
                   second: '2-digit'
                 })}
               </span>
            </div>
          ))}
       </div>
    </div>
  );
}
