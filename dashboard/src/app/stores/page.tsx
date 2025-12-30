'use client';
import { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';

// This will be replaced with actual data loading
const sampleStoreData = {
  STORE0001: {
    name: 'STORE0001',
    location: 'Warsaw',
    channel: 'Hypermarket',
    totalRevenue: 47758568,
    totalUnits: 87600,
    uniqueSkus: 102,
    avgTransaction: 545,
    forecasts: 124,
    criticalItems: 5,
    warningItems: 12,
  }
};

export default function StoresPage() {
  const [selectedStore, setSelectedStore] = useState('STORE0001');
  const stores = ['STORE0001', 'STORE0002', 'STORE0003', 'STORE0004', 'STORE0005', 'STORE0006'];
  const storeData = sampleStoreData[selectedStore as keyof typeof sampleStoreData] || sampleStoreData.STORE0001;

  // Sample trend data
  const salesTrend = [
    { month: 'Jan', sales: 3.8 },
    { month: 'Feb', sales: 3.2 },
    { month: 'Mar', sales: 4.5 },
    { month: 'Apr', sales: 4.2 },
    { month: 'May', sales: 5.1 },
    { month: 'Jun', sales: 4.8 },
  ];

  return (
    <div className='space-y-6'>
      {/* Header with Store Selector */}
      <div className='flex items-center justify-between'>
        <div>
          <h1 className='text-3xl font-bold text-gray-900'>Store Performance</h1>
          <p className='text-gray-500 mt-1'>Detailed analytics for individual stores</p>
        </div>
        <div className='flex items-center gap-3'>
          <label className='text-sm font-medium text-gray-700'> Select Store:</label>
          <select
            value={selectedStore}
            onChange={(e) => setSelectedStore(e.target.value)}
            className='px-6 py-3 border-2 border-blue-300 rounded-lg bg-white text-gray-900 font-semibold text-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition'
          >
            {stores.map(store => (
              <option key={store} value={store}>{store}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Store Info Card */}
      <div className='card bg-gradient-to-r from-blue-600 to-purple-600 text-white'>
        <div className='flex items-start justify-between'>
          <div>
            <h2 className='text-3xl font-bold'>{storeData.name}</h2>
            <div className='mt-2 flex gap-4'>
              <div className='flex items-center gap-2'>
                <span className='text-blue-200'></span>
                <span>{storeData.location}</span>
              </div>
              <div className='flex items-center gap-2'>
                <span className='text-blue-200'></span>
                <span>{storeData.channel}</span>
              </div>
            </div>
          </div>
          <div className='text-right'>
            <div className='text-4xl font-bold'>${(storeData.totalRevenue / 1000000).toFixed(1)}M</div>
            <div className='text-blue-200 text-sm'>Total Revenue</div>
          </div>
        </div>
      </div>

      {/* KPI Grid */}
      <div className='grid grid-cols-1 md:grid-cols-4 gap-4'>
        <div className='card border-l-4 border-blue-500'>
          <div className='text-sm text-gray-500'>Total Units Sold</div>
          <div className='text-3xl font-bold text-blue-600 mt-1'>{storeData.totalUnits.toLocaleString()}</div>
          <div className='text-xs text-gray-500 mt-1'>All time</div>
        </div>
        <div className='card border-l-4 border-green-500'>
          <div className='text-sm text-gray-500'>Unique SKUs</div>
          <div className='text-3xl font-bold text-green-600 mt-1'>{storeData.uniqueSkus}</div>
          <div className='text-xs text-green-600 mt-1'>In catalog</div>
        </div>
        <div className='card border-l-4 border-purple-500'>
          <div className='text-sm text-gray-500'>Avg Transaction</div>
          <div className='text-3xl font-bold text-purple-600 mt-1'>${storeData.avgTransaction}</div>
          <div className='text-xs text-gray-500 mt-1'>Per customer</div>
        </div>
        <div className='card border-l-4 border-orange-500'>
          <div className='text-sm text-gray-500'>Active Forecasts</div>
          <div className='text-3xl font-bold text-orange-600 mt-1'>{storeData.forecasts}</div>
          <div className='text-xs text-gray-500 mt-1'>7-day ahead</div>
        </div>
      </div>

      {/* Charts Row */}
      <div className='grid grid-cols-1 lg:grid-cols-2 gap-6'>
        {/* Sales Trend */}
        <div className='card'>
          <h3 className='section-title'>Monthly Sales Trend</h3>
          <ResponsiveContainer width='100%' height={250}>
            <LineChart data={salesTrend}>
              <CartesianGrid strokeDasharray='3 3' stroke='#eee' />
              <XAxis dataKey='month' stroke='#888' />
              <YAxis stroke='#888' />
              <Tooltip formatter={(value) => `$${value}M`} />
              <Line type='monotone' dataKey='sales' stroke='#1976D2' strokeWidth={3} dot={{ fill: '#1976D2', r: 5 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Inventory Status */}
        <div className='card'>
          <h3 className='section-title'>Inventory Status</h3>
          <div className='space-y-4 mt-4'>
            <div className='flex items-center justify-between p-4 bg-red-50 rounded-lg'>
              <div>
                <div className='text-sm text-gray-600'>Critical Items</div>
                <div className='text-2xl font-bold text-red-600'>{storeData.criticalItems}</div>
              </div>
              <div className='text-4xl'></div>
            </div>
            <div className='flex items-center justify-between p-4 bg-yellow-50 rounded-lg'>
              <div>
                <div className='text-sm text-gray-600'>Warning Items</div>
                <div className='text-2xl font-bold text-yellow-600'>{storeData.warningItems}</div>
              </div>
              <div className='text-4xl'></div>
            </div>
            <div className='flex items-center justify-between p-4 bg-green-50 rounded-lg'>
              <div>
                <div className='text-sm text-gray-600'>Healthy Stock</div>
                <div className='text-2xl font-bold text-green-600'>{storeData.uniqueSkus - storeData.criticalItems - storeData.warningItems}</div>
              </div>
              <div className='text-4xl'></div>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className='card bg-gradient-to-r from-gray-50 to-gray-100'>
        <h3 className='section-title'>Quick Actions for {storeData.name}</h3>
        <div className='grid grid-cols-2 md:grid-cols-4 gap-4 mt-4'>
          <a href={`/forecasts?store=${storeData.name}`} className='p-4 bg-white rounded-lg border-2 border-blue-200 hover:border-blue-500 transition text-center'>
            <div className='text-3xl mb-2'></div>
            <div className='font-semibold text-gray-900'>View Forecasts</div>
          </a>
          <a href={`/inventory?store=${storeData.name}`} className='p-4 bg-white rounded-lg border-2 border-green-200 hover:border-green-500 transition text-center'>
            <div className='text-3xl mb-2'></div>
            <div className='font-semibold text-gray-900'>Manage Inventory</div>
          </a>
          <a href={`/pricing?store=${storeData.name}`} className='p-4 bg-white rounded-lg border-2 border-purple-200 hover:border-purple-500 transition text-center'>
            <div className='text-3xl mb-2'></div>
            <div className='font-semibold text-gray-900'>Pricing Strategy</div>
          </a>
          <a href={`/analytics?store=${storeData.name}`} className='p-4 bg-white rounded-lg border-2 border-orange-200 hover:border-orange-500 transition text-center'>
            <div className='text-3xl mb-2'></div>
            <div className='font-semibold text-gray-900'>Analytics</div>
          </a>
        </div>
      </div>
    </div>
  );
}