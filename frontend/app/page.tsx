'use client';

import { useSimulator } from './hooks/useSimulator';
import OrderBook from './components/OrderBook';
import PriceChart from './components/PriceChart';
import TradeHistory from './components/TradeHistory';
import OrderEntry from './components/OrderEntry';
import MarketStats from './components/MarketStats';
import UserPositionPanel from './components/UserPosition';
import OrdersActivity from './components/OrdersActivity';
import TradesActivity from './components/TradesActivity';
import { Wifi, WifiOff } from 'lucide-react';

export default function Home() {
  const { data, isConnected } = useSimulator();

  if (!data) {
    return (
      <div className="flex h-screen w-full items-center justify-center bg-[#0B0E14] text-white flex-col gap-4">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#FCD535]"></div>
        <p className="text-gray-400">Connecting to Market Simulator...</p>
        {!isConnected && <p className="text-xs text-red-500">Ensure backend is running on port 8000</p>}
      </div>
    );
  }

  return (
    <div className="min-h-screen p-4 flex flex-col bg-[#0B0E14]">
       {/* Top Bar with Connection Status */}
       <div className="flex justify-end px-2 mb-2">
          {isConnected ? (
             <span className="flex items-center gap-1 text-[10px] text-[#0ECB81]">
                <Wifi size={12} /> Connected
             </span>
          ) : (
             <span className="flex items-center gap-1 text-[10px] text-[#F6465D]">
                <WifiOff size={12} /> Disconnected
             </span>
          )}
       </div>

       <MarketStats stats={data.stats} spread={data.orderbook.spread} />

       {/* Main Trading Grid */}
       <div className="flex-1 grid grid-cols-12 gap-4 mt-4">
          {/* Left Column: Order Book */}
          <div className="col-span-3 h-[450px]">
             <OrderBook 
               bids={data.orderbook.bids} 
               asks={data.orderbook.asks} 
               currentPrice={data.orderbook.current_price} 
             />
          </div>

          {/* Middle Column: Chart & Position */}
          <div className="col-span-6 flex flex-col gap-4 h-[450px]">
             <div className="flex-1">
                <PriceChart data={data.price_history} />
             </div>
             <div className="h-auto">
                <UserPositionPanel 
                    position={data.user_position} 
                    openOrders={data.user_open_orders} 
                />
             </div>
          </div>

          {/* Right Column: Order Entry */}
          <div className="col-span-3 h-[450px]">
             <OrderEntry />
          </div>
       </div>

       {/* Bottom Row: Trade History, Order Flow & Times & Trades */}
       <div className="grid grid-cols-12 gap-4 mt-4">
          {/* Trade History (Your trades) */}
          <div className="col-span-3 h-[350px]">
             <div className="h-full overflow-hidden glass-panel">
                <TradeHistory trades={data.trades} />
             </div>
          </div>

          {/* Order Flow (orders placed on book) */}
          <div className="col-span-4 h-[350px]">
             <OrdersActivity activities={data.agent_activities || []} />
          </div>

          {/* Times & Trades (executed trades) */}
          <div className="col-span-5 h-[350px]">
             <TradesActivity activities={data.agent_activities || []} />
          </div>
       </div>
    </div>
  );
}

