'use client';
import { useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

const inventoryData = [
  { sku: 'SKU0001', store: 'STORE0001', stock: 45, reorder: 200, safety: 50, status: 'CRITICAL', risk: 'HIGH', daysLeft: 2 },
  { sku: 'SKU0002', store: 'STORE0001', stock: 320, reorder: 0, safety: 100, status: 'OK', risk: 'LOW', daysLeft: 15 },
  { sku: 'SKU0003', store: 'STORE0002', stock: 85, reorder: 150, safety: 80, status: 'WARNING', risk: 'MEDIUM', daysLeft: 5 },
  { sku: 'SKU0004', store: 'STORE0003', stock: 550, reorder: 0, safety: 120, status: 'OK', risk: 'LOW', daysLeft: 22 },
  { sku: 'SKU0005', store: 'STORE0004', stock: 18, reorder: 250, safety: 60, status: 'CRITICAL', risk: 'CRITICAL', daysLeft: 1 },
  { sku: 'SKU0006', store: 'STORE0005', stock: 180, reorder: 50, safety: 90, status: 'WARNING', risk: 'MEDIUM', daysLeft: 7 },
  { sku: 'SKU0007', store: 'STORE0006', stock: 420, reorder: 0, safety: 110, status: 'OK', risk: 'LOW', daysLeft: 18 },
  { sku: 'SKU0008', store: 'STORE0007', stock: 72, reorder: 180, safety: 75, status: 'WARNING', risk: 'MEDIUM', daysLeft: 4 },
];

const stockLevelData = [
  { range: '0-50', count: 3, color: '#F44336' },
  { range: '51-100', count: 2, color: '#FF9800' },
  { range: '101-200', count: 1, color: '#FFC107' },
  { range: '201+', count: 2, color: '#4CAF50' },
];

export default function InventoryPage() {
  const [filter, setFilter] = useState('all');
  
  const filteredData = filter === 'all' ? inventoryData : inventoryData.filter(i => i.status === filter);
  const critical = inventoryData.filter(i => i.status === 'CRITICAL').length;
  const warning = inventoryData.filter(i => i.status === 'WARNING').length;
  const ok = inventoryData.filter(i => i.status === 'OK').length;

  return (
    <div className='space-y-6'>
      {/* Header */}
      <div>
        <h1 className='text-3xl font-bold text-gray-900'>Inventory Management</h1>
        <p className='text-gray-500 mt-1'>Real-time stock levels and reorder recommendations</p>
      </div>

      {/* Summary Cards */}
      <div className='grid grid-cols-1 md:grid-cols-4 gap-4'>
        <div className='card border-l-4 border-red-500'>
          <div className='text-sm text-gray-500'>Critical Items</div>
          <div className='text-3xl font-bold text-red-600 mt-1'>{critical}</div>
          <div className='text-xs text-red-600 mt-1'>Immediate action required</div>
        </div>
        <div className='card border-l-4 border-yellow-500'>
          <div className='text-sm text-gray-500'>Warning Items</div>
          <div className='text-3xl font-bold text-yellow-600 mt-1'>{warning}</div>
          <div className='text-xs text-yellow-600 mt-1'>Needs attention soon</div>
        </div>
        <div className='card border-l-4 border-green-500'>
          <div className='text-sm text-gray-500'>Healthy Stock</div>
          <div className='text-3xl font-bold text-green-600 mt-1'>{ok}</div>
          <div className='text-xs text-green-600 mt-1'>Optimal levels</div>
        </div>
        <div className='card border-l-4 border-blue-500'>
          <div className='text-sm text-gray-500'>Total Reorder Value</div>
          <div className='text-3xl font-bold text-blue-600 mt-1'>$125K</div>
          <div className='text-xs text-gray-500 mt-1'>Across all items</div>
        </div>
      </div>

      {/* Charts Row */}
      <div className='grid grid-cols-1 lg:grid-cols-2 gap-6'>
        <div className='card'>
          <h3 className='section-title'>Stock Level Distribution</h3>
          <ResponsiveContainer width='100%' height={250}>
            <BarChart data={stockLevelData}>
              <CartesianGrid strokeDasharray='3 3' stroke='#eee' />
              <XAxis dataKey='range' stroke='#888' />
              <YAxis stroke='#888' />
              <Tooltip />
              <Bar dataKey='count' radius={[8, 8, 0, 0]}>
                {stockLevelData.map((entry, index) => (
                  <Cell key={index} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        
        <div className='card'>
          <h3 className='section-title'>Risk Summary</h3>
          <div className='space-y-4 mt-4'>
            <div className='flex items-center justify-between p-4 bg-red-50 rounded-lg'>
              <div>
                <div className='text-sm text-gray-600'>Critical Risk</div>
                <div className='text-2xl font-bold text-red-600'>2 items</div>
              </div>
              <div className='text-4xl'></div>
            </div>
            <div className='flex items-center justify-between p-4 bg-yellow-50 rounded-lg'>
              <div>
                <div className='text-sm text-gray-600'>Medium Risk</div>
                <div className='text-2xl font-bold text-yellow-600'>3 items</div>
              </div>
              <div className='text-4xl'></div>
            </div>
            <div className='flex items-center justify-between p-4 bg-green-50 rounded-lg'>
              <div>
                <div className='text-sm text-gray-600'>Low Risk</div>
                <div className='text-2xl font-bold text-green-600'>3 items</div>
              </div>
              <div className='text-4xl'></div>
            </div>
          </div>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className='card'>
        <div className='flex gap-2 mb-4'>
          {['all', 'CRITICAL', 'WARNING', 'OK'].map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
                filter === f ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {f === 'all' ? 'All Items' : f}
            </button>
          ))}
        </div>

        {/* Inventory Table */}
        <div className='overflow-x-auto'>
          <table className='w-full'>
            <thead>
              <tr className='text-left text-sm text-gray-500 border-b'>
                <th className='pb-3 font-medium'>SKU</th>
                <th className='pb-3 font-medium'>Store</th>
                <th className='pb-3 font-medium text-right'>Current</th>
                <th className='pb-3 font-medium text-right'>Safety</th>
                <th className='pb-3 font-medium text-right'>Reorder</th>
                <th className='pb-3 font-medium'>Status</th>
                <th className='pb-3 font-medium'>Risk</th>
                <th className='pb-3 font-medium text-right'>Days Left</th>
                <th className='pb-3 font-medium'>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredData.map((item, idx) => (
                <tr key={idx} className='border-b hover:bg-gray-50'>
                  <td className='py-3 font-mono text-sm font-medium'>{item.sku}</td>
                  <td className='py-3 text-sm'>{item.store}</td>
                  <td className='py-3 text-right font-bold'>{item.stock}</td>
                  <td className='py-3 text-right text-gray-600'>{item.safety}</td>
                  <td className='py-3 text-right'>{item.reorder}</td>
                  <td className='py-3'>
                    <span className={
                      item.status === 'CRITICAL' ? 'badge-critical' :
                      item.status === 'WARNING' ? 'badge-warning' : 'badge-success'
                    }>{item.status}</span>
                  </td>
                  <td className='py-3'>
                    <span className={
                      item.risk === 'CRITICAL' ? 'badge-critical' :
                      item.risk === 'HIGH' ? 'badge-critical' :
                      item.risk === 'MEDIUM' ? 'badge-warning' : 'badge-success'
                    }>{item.risk}</span>
                  </td>
                  <td className='py-3 text-right font-medium'>{item.daysLeft}d</td>
                  <td className='py-3'>
                    {item.reorder > 0 ? (
                      <button className='text-sm font-medium text-blue-600 hover:text-blue-800'>
                        Reorder Now
                      </button>
                    ) : (
                      <span className='text-sm text-gray-400'>No action</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}