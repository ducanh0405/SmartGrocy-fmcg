'use client';

import { useState, useEffect } from 'react';
import { useStore } from '@/components/StoreContext';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';
import Breadcrumb from '@/components/Breadcrumb';

interface PricingStrategy {
  sku_id: string;
  current_price: number;
  recommended_price: number;
  price_elasticity: number;
  strategy: string;
}

export default function PricingPage() {
  const { selectedStore } = useStore();
  const [strategies, setStrategies] = useState<PricingStrategy[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!selectedStore) return;

    setLoading(true);
    fetch('/api/pricing')
      .then(res => res.json())
      .then(data => {
        if (data.success && data.data) {
          setStrategies(data.data.slice(0, 50));
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [selectedStore]);

  if (loading) return <div className="text-center p-10 text-xl text-gray-500">Loading...</div>;

  const totalStrategies = strategies.length;
  const avgChange = strategies.length
    ? (strategies.reduce((sum, s) => sum + ((s.recommended_price - s.current_price) / s.current_price * 100), 0) / strategies.length).toFixed(1)
    : 0;

  const strategyCounts = strategies.reduce((acc, curr) => {
    acc[curr.strategy] = (acc[curr.strategy] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const pieData = Object.entries(strategyCounts).map(([name, value]) => ({ name, value }));
  const COLORS = ['#0088FE', '#00C49F', '#FFBB28'];

  return (
    <div className='space-y-6'>
      <Breadcrumb />
      <div className='bg-gradient-to-r from-green-600 to-emerald-600 rounded-xl p-6 text-white'>
        <h1 className='text-3xl font-bold'>🏷️ Pricing Strategy</h1>
        <p className='text-green-100 mt-2'>
          Optimized price recommendations for <span className='font-bold bg-white/20 px-2 py-1 rounded'>{selectedStore?.name}</span>
        </p>
      </div>

      <div className='grid grid-cols-1 md:grid-cols-2 gap-4'>
        <div className='card bg-green-50 border-l-4 border-green-500'>
          <div className='text-sm text-green-700 font-medium'>Active Strategies</div>
          <div className='text-3xl font-bold text-green-900 mt-1'>{totalStrategies}</div>
          <div className='text-xs text-green-600'>Products with recommendations</div>
        </div>
        <div className='card bg-blue-50 border-l-4 border-blue-500'>
          <div className='text-sm text-blue-700 font-medium'>Avg Price Change</div>
          <div className='text-3xl font-bold text-blue-900 mt-1'>{avgChange}%</div>
          <div className='text-xs text-blue-600'>vs current price</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="font-bold text-lg mb-4">Strategy Distribution</h3>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
                label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card overflow-x-auto">
          <h3 className="font-bold text-lg mb-4">Top 10 Recommendations</h3>
          <table className='w-full text-sm'>
            <thead className='bg-gray-100 border-y'>
              <tr>
                <th className='py-2 px-3 text-left text-gray-700'>
                  Product
                  <div className='text-xs font-normal text-gray-500'>SKU</div>
                </th>
                <th className='py-2 px-3 text-right text-gray-700'>
                  Current Price
                  <div className='text-xs font-normal text-gray-500'>Now</div>
                </th>
                <th className='py-2 px-3 text-right text-gray-700'>
                  Recommended
                  <div className='text-xs font-normal text-gray-500'>New</div>
                </th>
                <th className='py-2 px-3 text-right text-gray-700'>
                  Change
                  <div className='text-xs font-normal text-gray-500'>%</div>
                </th>
              </tr>
            </thead>
            <tbody className='divide-y'>
              {strategies.slice(0, 10).map((item, i) => {
                const change = ((item.recommended_price - item.current_price) / item.current_price * 100).toFixed(1);
                return (
                  <tr key={i} className='hover:bg-gray-50'>
                    <td className='py-2 px-3 font-mono font-medium text-blue-600'>{item.sku_id}</td>
                    <td className='py-2 px-3 text-right text-gray-600'>${item.current_price.toFixed(2)}</td>
                    <td className='py-2 px-3 text-right font-bold'>${item.recommended_price.toFixed(2)}</td>
                    <td className={`py-2 px-3 text-right font-bold ${Number(change) > 0 ? 'text-green-600' : 'text-red-500'}`}>
                      {Number(change) > 0 ? '+' : ''}{change}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}