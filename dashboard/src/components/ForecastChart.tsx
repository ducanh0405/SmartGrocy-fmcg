'use client';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface ForecastData {
  date: string;
  prediction: number;
  lower: number;
  upper: number;
}

export function ForecastChart({ data }: { data: ForecastData[] }) {
  return (
    <div className='card h-80'>
      <h3 className='section-title'>Demand Forecast</h3>
      <ResponsiveContainer width='100%' height='85%'>
        <AreaChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id='colorUpper' x1='0' y1='0' x2='0' y2='1'>
              <stop offset='5%' stopColor='#1976D2' stopOpacity={0.3}/>
              <stop offset='95%' stopColor='#1976D2' stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray='3 3' stroke='#eee' />
          <XAxis dataKey='date' stroke='#888' fontSize={12} />
          <YAxis stroke='#888' fontSize={12} />
          <Tooltip />
          <Area type='monotone' dataKey='upper' stroke='#90CAF9' fill='#E3F2FD' />
          <Area type='monotone' dataKey='prediction' stroke='#1976D2' fill='url(#colorUpper)' strokeWidth={2} />
          <Area type='monotone' dataKey='lower' stroke='#90CAF9' fill='#E3F2FD' />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
