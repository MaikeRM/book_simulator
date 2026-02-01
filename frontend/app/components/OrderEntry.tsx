'use client';

import { useState, useEffect } from 'react';
import { api } from '../services/api';
import { MarketImpactEstimate } from '../types';

export default function OrderEntry() {
  const [side, setSide] = useState<'buy' | 'sell'>('buy');
  const [type, setType] = useState<'limit' | 'market'>('limit');
  const [price, setPrice] = useState<string>('');
  const [size, setSize] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [impact, setImpact] = useState<MarketImpactEstimate | null>(null);

  // Estimativa de impacto quando size muda (apenas para market orders)
  useEffect(() => {
    const fetchImpact = async () => {
      if (type === 'market' && size && parseFloat(size) > 0) {
        try {
          const res = await api.estimateImpact(side, parseFloat(size));
          setImpact(res.impact);
        } catch (e) {
          console.error(e);
          setImpact(null);
        }
      } else {
        setImpact(null);
      }
    };

    const timeout = setTimeout(fetchImpact, 300); // Debounce
    return () => clearTimeout(timeout);
  }, [size, side, type]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!size) return;
    
    setLoading(true);
    try {
      await api.placeUserOrder({
        side,
        size: parseFloat(size),
        order_type: type,
        price: type === 'limit' && price ? parseFloat(price) : undefined
      });
      // Clear inputs but keep settings
      setSize('');
      setImpact(null);
    } catch (err) {
      console.error(err);
      alert('Order failed: ' + err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="glass-panel p-4 h-full flex flex-col gap-4">
       <div className="flex bg-[#0B0E14] rounded p-1">
          <button 
             className={`flex-1 py-2 text-sm font-bold rounded transition-colors ${side === 'buy' ? 'bg-[#0ECB81] text-white' : 'text-gray-400 hover:text-white'}`}
             onClick={() => setSide('buy')}
           >
             BUY
           </button>
           <button 
             className={`flex-1 py-2 text-sm font-bold rounded transition-colors ${side === 'sell' ? 'bg-[#F6465D] text-white' : 'text-gray-400 hover:text-white'}`}
             onClick={() => setSide('sell')}
           >
             SELL
           </button>
       </div>

       <div className="flex gap-4 text-xs font-bold text-gray-400 px-1">
          <button 
            className={`transition-colors ${type === 'limit' ? 'text-[#FCD535]' : 'hover:text-white'}`}
            onClick={() => setType('limit')}
          >
            Limit
          </button>
          <button 
            className={`transition-colors ${type === 'market' ? 'text-[#FCD535]' : 'hover:text-white'}`}
            onClick={() => setType('market')}
          >
            Market
          </button>
       </div>

       <form onSubmit={handleSubmit} className="space-y-4 flex-1">
          {type === 'limit' && (
             <div className="bg-[#1E2329] rounded px-3 py-2 flex items-center justify-between border border-transparent focus-within:border-[#FCD535] transition-colors">
                <label className="text-gray-400 text-xs">Price</label>
                <div className="flex items-center gap-2">
                    <input 
                      type="number" 
                      step="0.01"
                      className="bg-transparent text-right text-white outline-none w-24 text-sm font-mono" 
                      placeholder="0.00"
                      value={price}
                      onChange={e => setPrice(e.target.value)}
                    />
                    <span className="text-gray-500 text-xs">USD</span>
                </div>
             </div>
          )}

          <div className="bg-[#1E2329] rounded px-3 py-2 flex items-center justify-between border border-transparent focus-within:border-[#FCD535] transition-colors">
             <label className="text-gray-400 text-xs">Amount</label>
             <div className="flex items-center gap-2">
                <input 
                  type="number" 
                  step="0.0001"
                  className="bg-transparent text-right text-white outline-none w-24 text-sm font-mono" 
                  placeholder="0.00"
                  value={size}
                  onChange={e => setSize(e.target.value)}
                />
                <span className="text-gray-500 text-xs">BTC</span>
             </div>
          </div>

          {/* Impact Info */}
          {impact && (
            <div className="text-xs space-y-1 bg-[#1E2329]/50 p-2 rounded">
                <div className="flex justify-between text-gray-400">
                    <span>Est. Price</span>
                    <span className="font-mono text-gray-200">{impact.estimated_avg_price.toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-gray-400">
                    <span>Slippage</span>
                    <span className={`font-mono ${impact.estimated_slippage_pct > 0.5 ? 'text-[#F6465D]' : 'text-gray-200'}`}>
                        {impact.estimated_slippage_pct.toFixed(4)}%
                    </span>
                </div>
                {impact.warning && (
                    <div className="text-[#F6465D] mt-1 text-[10px] leading-tight border-t border-[#F6465D]/30 pt-1">
                        ⚠️ {impact.warning}
                    </div>
                )}
            </div>
          )}

          <button 
            type="submit"
            disabled={loading || !size}
            className={`w-full py-3 rounded font-bold text-sm transition-all transform active:scale-[0.98] ${loading || !size ? 'opacity-50 cursor-not-allowed' : 'hover:opacity-90'} ${
              side === 'buy' ? 'bg-[#0ECB81] text-white shadow-[0_0_10px_rgba(14,203,129,0.3)]' : 'bg-[#F6465D] text-white shadow-[0_0_10px_rgba(246,70,93,0.3)]'
            }`}
          >
             {loading ? 'Processing...' : `${side.toUpperCase()} BTC`}
          </button>
       </form>
    </div>
  );
}

