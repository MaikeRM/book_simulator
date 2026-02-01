'use client';

import { Order } from '../types';

interface OrderBookProps {
  bids: Order[];
  asks: Order[];
  currentPrice: number;
}

export default function OrderBook({ bids, asks, currentPrice }: OrderBookProps) {
  const maxTotal = Math.max(
    ...bids.map(o => o.size),
    ...asks.map(o => o.size)
  );

  return (
    <div className="glass-panel p-4 h-full flex flex-col">
      <h2 className="text-gray-400 text-sm font-semibold mb-3">Order Book</h2>
      
      <div className="flex-1 overflow-y-auto font-mono text-xs">
        {/* Asks (Sell Orders) - Reversed so highest price is at top? 
            Usually standard view is: 
            Ask High
            Ask Low
            ---
            Bid High 
            Bid Low
        */}
        <div className="flex flex-col-reverse justify-end pb-1">
          {asks.slice(0,10).reverse().map((order) => (
            <div key={order.id} className="flex justify-between items-center relative py-0.5 hover:bg-[#252a36] cursor-pointer">
              <div 
                className="absolute right-0 top-0 bottom-0 bg-[#F6465D] opacity-10" 
                style={{ width: `${(order.size / maxTotal) * 100}%` }}
              />
              <span className="text-[#F6465D] z-10 pl-2 flex items-center">
                 {order.user_order && <span className="w-1.5 h-1.5 rounded-full bg-[#FCD535] mr-1.5"></span>}
                 {order.price.toFixed(2)}
              </span>
              <span className="text-gray-300 z-10 pr-2">{order.size.toFixed(4)}</span>
            </div>
          ))}
        </div>

        <div className="text-xl font-bold text-center py-2 text-white border-y border-[#2B3139] my-1">
          {currentPrice.toFixed(2)} <span className="text-xs text-gray-500 font-normal">$</span>
        </div>

        {/* Bids (Buy Orders) */}
        <div className="pt-1">
          {bids.slice(0,10).map((order) => (
            <div key={order.id} className="flex justify-between items-center relative py-0.5 hover:bg-[#252a36] cursor-pointer">
              <div 
                className="absolute right-0 top-0 bottom-0 bg-[#0ECB81] opacity-10" 
                style={{ width: `${(order.size / maxTotal) * 100}%` }}
              />
              <span className="text-[#0ECB81] z-10 pl-2 flex items-center">
                 {order.user_order && <span className="w-1.5 h-1.5 rounded-full bg-[#FCD535] mr-1.5"></span>}
                 {order.price.toFixed(2)}
              </span>
              <span className="text-gray-300 z-10 pr-2">{order.size.toFixed(4)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
