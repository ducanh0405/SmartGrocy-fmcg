'use client';
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts';

interface ChannelData {
  name: string;
  revenue: number;
  share: number;
  color: string;
}

export function ChannelChart({ data }: { data: ChannelData[] }) {
  return (
    <div className='card h-80'>
      <h3 className='section-title'>Channel Performance</h3>
      <ResponsiveContainer width='100%' height='85%'>
        <PieChart>
          <Pie
            data={data}
            dataKey='share'
            nameKey='name'
            cx='50%'
            cy='50%'
            innerRadius={50}
            outerRadius={80}
            paddingAngle={2}
            label={({ name, share }) => name + ' ' + share.toFixed(1) + '%'}
            labelLine={false}
          >
            {data.map((entry, index) => (
              <Cell key={index} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip 
            formatter={(value: number) => value.toFixed(1) + '%'}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
