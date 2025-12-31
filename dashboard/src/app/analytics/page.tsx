'use client';

import { useState, useEffect } from 'react';
import { useStore } from '@/components/StoreContext';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

export default function AnalyticsPage() {
  const { selectedStore } = useStore();
  const [loading, setLoading] = useState(false);

  // Sample Analytics Data
  const abcCategories = [
    { segment: 'A-High Value', products: 15, revenue: 80, color: '#22c55e' },
    { segment: 'B-Medium Value', products: 35, revenue: 15, color: '#3b82f6' },
    { segment: 'C-Low Value', products: 50, revenue: 5, color: '#f59e0b' }
  ];

  const customerSegments = [
    { name: 'Champions', count: 120, value: 45000, color: '#22c55e' },
    { name: 'Loyal', count: 85, value: 28000, color: '#3b82f6' },
    { name: 'At Risk', count: 45, value: 12000, color: '#f59e0b' },
    { name: 'Lost', count: 30, value: 5000, color: '#ef4444' }
  ];

  const weatherImpact = [
    { condition: 'Sunny', sales: 8500, category: 'Beverages' },
    { condition: 'Rainy', sales: 6200, category: 'Beverages' },
    { condition: 'Cold', sales: 7800, category: 'Hot Drinks' }
  ];

  return (
    <div className='space-y-6'>
      {/* Header */}
      <div className='bg-gradient-to-r from-indigo-600 to-purple-600 rounded-xl p-6 text-white'>
        <h1 className='text-3xl font-bold'>📊 Advanced Analytics</h1>
        <p className='text-indigo-100 mt-2'>
          Deep insights for <span className='font-bold bg-white/20 px-2 py-1 rounded'>{selectedStore?.name}</span>
        </p>
      </div>

      {/* ABC Analysis */}
      <div className='card'>
        <h3 className='text-lg font-bold text-gray-900 mb-4 flex items-center gap-2'>
          <span>🎯</span>
          <span>ABC Product Analysis</span>
        </h3>
        <div className='text-sm text-gray-600 mb-4'>
          Products categorized by revenue contribution (Pareto principle)
        </div>

        <div className='grid grid-cols-1 md:grid-cols-3 gap-4'>
          {abcCategories.map((cat, idx) => (
            <div key={idx} className='p-4 rounded-lg border-2' style={{ borderColor: cat.color, backgroundColor: `${cat.color}10` }}>
              <div className='flex items-center justify-between mb-2'>
                <div className='font-bold text-gray-900'>{cat.segment}</div>
                <div className='text-2xl font-bold' style={{ color: cat.color }}>{cat.revenue}%</div>
              </div>
              <div className='text-sm text-gray-600'>
                {cat.products}% of products generate {cat.revenue}% of revenue
              </div>
              <div className='mt-2 bg-gray-200 rounded-full h-2'>
                <div className='h-2 rounded-full' style={{ width: `${cat.revenue}%`, backgroundColor: cat.color }}></div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Customer Segmentation */}
      <div className='grid grid-cols-1 lg:grid-cols-2 gap-6'>
        <div className='card'>
          <h3 className='text-lg font-bold text-gray-900 mb-4'>👥 Customer Segments (RFM)</h3>
          <div className='text-sm text-gray-600 mb-4'>
            Based on Recency, Frequency, and Monetary value
          </div>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={customerSegments}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="count"
              >
                {customerSegments.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className='card'>
          <h3 className='text-lg font-bold text-gray-900 mb-4'>💰 Segment Value</h3>
          <div className='space-y-3 mt-6'>
            {customerSegments.map((seg, idx) => (
              <div key={idx} className='flex items-center justify-between p-3 rounded-lg' style={{ backgroundColor: `${seg.color}10` }}>
                <div>
                  <div className='font-semibold text-gray-900'>{seg.name}</div>
                  <div className='text-sm text-gray-600'>{seg.count} customers</div>
                </div>
                <div className='text-xl font-bold' style={{ color: seg.color }}>
                  ${(seg.value / 1000).toFixed(1)}K
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Weather Impact */}
      <div className='card'>
        <h3 className='text-lg font-bold text-gray-900 mb-4 flex items-center gap-2'>
          <span>🌤️</span>
          <span>Weather Impact on Sales</span>
        </h3>
        <div className='text-sm text-gray-600 mb-4'>
          How different weather conditions affect product sales
        </div>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={weatherImpact}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="condition" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="sales" fill="#3b82f6" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Quick Stats */}
      <div className='grid grid-cols-1 md:grid-cols-4 gap-4'>
        <div className='card bg-blue-50 border-l-4 border-blue-500'>
          <div className='text-sm text-blue-700 font-medium'>Total Segments</div>
          <div className='text-3xl font-bold text-blue-900 mt-1'>{customerSegments.length}</div>
          <div className='text-xs text-blue-600'>RFM categories</div>
        </div>
        <div className='card bg-green-50 border-l-4 border-green-500'>
          <div className='text-sm text-green-700 font-medium'>Top Segment</div>
          <div className='text-xl font-bold text-green-900 mt-1'>Champions</div>
          <div className='text-xs text-green-600'>120 high-value customers</div>
        </div>
        <div className='card bg-purple-50 border-l-4 border-purple-500'>
          <div className='text-sm text-purple-700 font-medium'>ABC Groups</div>
          <div className='text-3xl font-bold text-purple-900 mt-1'>3</div>
          <div className='text-xs text-purple-600'>Product categories</div>
        </div>
        <div className='card bg-orange-50 border-l-4 border-orange-500'>
          <div className='text-sm text-orange-700 font-medium'>Weather Tracked</div>
          <div className='text-3xl font-bold text-orange-900 mt-1'>3</div>
          <div className='text-xs text-orange-600'>Conditions</div>
        </div>
      </div>
    </div>
  );
}