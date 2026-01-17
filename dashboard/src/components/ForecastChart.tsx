'use client';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface ForecastData {
  date: string;
  prediction: number;
  lower: number;
  upper: number;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="glass-panel p-3 rounded-lg border border-border/50 bg-slate-900/90 shadow-xl">
        <p className="text-text-muted text-xs mb-2 font-medium bg-slate-800/50 px-2 py-1 rounded inline-block">{label}</p>
        <div className="space-y-1">
          <p className="text-emerald-400 text-sm font-bold flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            Forecast: {payload[0].value}
          </p>
          <p className="text-primary text-xs flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-primary/50" />
            Range: {payload[2].value} - {payload[1].value}
          </p>
        </div>
      </div>
    );
  }
  return null;
};

export function ForecastChart({ data }: { data: ForecastData[] }) {
  return (
    <div className='glass-card p-6 h-[400px] border border-slate-800/60 relative overflow-hidden'>
      {/* Background Ambience */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-blue-600/5 rounded-full blur-[80px] -z-10" />
      
      <div className="flex justify-between items-center mb-6">
        <h3 className='section-title !mb-0 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-cyan-300'>Demand Forecast AI</h3>
        <span className="text-xs px-2 py-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 text-emerald-400 flex items-center gap-1">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
          Live Model
        </span>
      </div>
      
      <ResponsiveContainer width='100%' height='85%'>
        <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id='colorPrediction' x1='0' y1='0' x2='0' y2='1'>
              <stop offset='5%' stopColor='#3b82f6' stopOpacity={0.3}/>
              <stop offset='95%' stopColor='#3b82f6' stopOpacity={0}/>
            </linearGradient>
            <linearGradient id='colorBounds' x1='0' y1='0' x2='0' y2='1'>
              <stop offset='5%' stopColor='#10b981' stopOpacity={0.1}/>
              <stop offset='95%' stopColor='#10b981' stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray='3 3' stroke='#1e293b' vertical={false} />
          <XAxis 
            dataKey='date' 
            stroke='#64748b' 
            fontSize={12} 
            tickLine={false} 
            axisLine={false} 
            dy={10}
          />
          <YAxis 
            stroke='#64748b' 
            fontSize={12} 
            tickLine={false} 
            axisLine={false} 
            dx={-10}
            tickFormatter={(value) => `${value}`}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ stroke: '#3b82f6', strokeWidth: 1, strokeDasharray: '5 5' }} />
          {/* Confidence Interval Area */}
            <Area 
            type='monotone' 
            dataKey='upper' 
            stackId="1" 
            stroke='transparent' 
            fill='url(#colorBounds)' 
          />
          <Area 
            type='monotone' 
            dataKey='lower' 
            stackId="2" 
            stroke='transparent' 
            fill='transparent' 
          />
          {/* Main Prediction Line */}
          <Area 
            type='basis' 
            dataKey='prediction' 
            stroke='#3b82f6' 
            strokeWidth={3} 
            fill='url(#colorPrediction)' 
            activeDot={{ r: 6, strokeWidth: 0, fill: '#60a5fa' }} 
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
