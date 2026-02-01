'use client';

import { ResponsiveContainer, AreaChart, Area, YAxis, XAxis, Tooltip } from 'recharts';

interface PriceChartProps {
  data: number[];
}

export default function PriceChart({ data }: PriceChartProps) {
  const chartData = data.map((price, i) => ({ price, time: i }));
  const min = Math.min(...data);
  const max = Math.max(...data);
  const domain = [min - (max-min)*0.1, max + (max-min)*0.1];

  const isUp = data.length > 1 && data[data.length-1] >= data[data.length-2];
  const color = isUp ? "#0ECB81" : "#F6465D";

  return (
    <div className="glass-panel p-4 h-full w-full flex flex-col">
       <div className="flex justify-between mb-2">
            <h2 className="text-gray-400 text-sm font-semibold">Market Depth & Price</h2>
            <div className="flex gap-2 text-xs">
                <span className="px-2 py-1 bg-[#2B3139] rounded text-white cursor-pointer hover:bg-gray-600">1H</span>
                <span className="px-2 py-1 bg-[#2B3139] rounded text-white cursor-pointer hover:bg-gray-600">4H</span>
                <span className="px-2 py-1 bg-[#2B3139] rounded text-white cursor-pointer hover:bg-gray-600">1D</span>
            </div>
       </div>
       
       <div className="flex-1 w-full min-h-[300px]">
         <ResponsiveContainer width="100%" height="100%">
           <AreaChart data={chartData}>
             <defs>
               <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
                 <stop offset="5%" stopColor={color} stopOpacity={0.3}/>
                 <stop offset="95%" stopColor={color} stopOpacity={0}/>
               </linearGradient>
             </defs>
             <XAxis dataKey="time" hide />
             <YAxis 
                domain={domain} 
                orientation="right" 
                tick={{fill: '#848E9C', fontSize: 11}} 
                axisLine={false}
                tickLine={false}
                tickFormatter={(val) => val.toFixed(2)}
             />
             <Tooltip 
                contentStyle={{backgroundColor: '#1E2329', border: 'none', borderRadius: '4px'}}
                itemStyle={{color: '#fff'}}
                labelStyle={{display: 'none'}}
                formatter={(value: number) => [value.toFixed(2), 'Price']}
             />
             <Area 
                type="monotone" 
                dataKey="price" 
                stroke={color} 
                fillOpacity={1} 
                fill="url(#colorPrice)" 
                strokeWidth={2}
                isAnimationActive={false}
             />
           </AreaChart>
         </ResponsiveContainer>
       </div>
    </div>
  );
}
