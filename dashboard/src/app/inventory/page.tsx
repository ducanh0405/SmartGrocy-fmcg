'use client';

import { useState, useEffect } from 'react';
import { useStore } from '@/components/StoreContext';
import Breadcrumb from '@/components/Breadcrumb';

interface InventoryItem {
  sku_id: string;
  store_id: string;
  current_stock: number;
  reorder_point: number;
  safety_stock: number;
  priority: string;
  product_name?: string;
}

// Standardized status calculation to ensure consistency
function getInventoryStatus(item: InventoryItem): 'CRITICAL' | 'WARNING' | 'HEALTHY' {
  if (item.priority === 'HIGH_RISK') return 'CRITICAL';
  if (item.current_stock <= item.reorder_point) return 'WARNING';
  return 'HEALTHY';
}

export default function InventoryPage() {
  const { selectedStore } = useStore();
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!selectedStore) return;

    setLoading(true);
    fetch('/api/inventory')
      .then(res => res.json())
      .then(data => {
        if (data.success && data.data) {
          // Filter by selected store
          const storeItems = data.data.filter((item: InventoryItem) => item.store_id === selectedStore.id);
          setItems(storeItems);
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [selectedStore]);

  if (loading) return <div className="text-center p-10 text-xl text-gray-500">Loading...</div>;

  // Use standardized status calculation for ALL counts
  const criticalCount = items.filter(i => getInventoryStatus(i) === 'CRITICAL').length;
  const warningCount = items.filter(i => getInventoryStatus(i) === 'WARNING').length;
  const healthyCount = items.filter(i => getInventoryStatus(i) === 'HEALTHY').length;

  return (
    <div className='space-y-6'>
      <Breadcrumb />

      <div className='bg-gradient-to-r from-purple-600 to-indigo-600 rounded-xl p-6 text-white'>
        <h1 className='text-3xl font-bold'>📦 Inventory Management</h1>
        <p className='text-purple-100 mt-2'>
          Stock monitoring for <span className='font-bold bg-white/20 px-2 py-1 rounded'>{selectedStore?.name}</span>
        </p>
      </div>

      <div className='grid grid-cols-1 md:grid-cols-3 gap-4'>
        <div className='card border-l-4 border-red-500 bg-red-50'>
          <div className='flex items-center justify-between'>
            <div>
              <div className='text-sm text-red-700 font-bold'>CRITICAL</div>
              <div className='text-3xl font-bold text-red-900 mt-1'>{criticalCount}</div>
              <div className='text-xs text-red-600'>Immediate reorder needed</div>
            </div>
            <div className='text-4xl'>🚨</div>
          </div>
        </div>
        <div className='card border-l-4 border-yellow-500 bg-yellow-50'>
          <div className='flex items-center justify-between'>
            <div>
              <div className='text-sm text-yellow-700 font-bold'>WARNING</div>
              <div className='text-3xl font-bold text-yellow-900 mt-1'>{warningCount}</div>
              <div className='text-xs text-yellow-600'>Below reorder point</div>
            </div>
            <div className='text-4xl'>⚠️</div>
          </div>
        </div>
        <div className='card border-l-4 border-green-500 bg-green-50'>
          <div className='flex items-center justify-between'>
            <div>
              <div className='text-sm text-green-700 font-bold'>HEALTHY</div>
              <div className='text-3xl font-bold text-green-900 mt-1'>{healthyCount}</div>
              <div className='text-xs text-green-600'>Adequate stock</div>
            </div>
            <div className='text-4xl'>✅</div>
          </div>
        </div>
      </div>

      <div className='card'>
        <h3 className='font-bold text-lg mb-4'>📋 Detailed Inventory Table</h3>
        <div className='overflow-x-auto'>
          <table className='w-full text-sm'>
            <thead className='bg-gray-100 border-y'>
              <tr>
                <th className='py-3 px-4 text-left text-gray-700'>
                  SKU
                  <div className='text-xs font-normal text-gray-500'>Product Code</div>
                </th>
                <th className='py-3 px-4 text-left text-gray-700'>
                  Product
                  <div className='text-xs font-normal text-gray-500'>Name</div>
                </th>
                <th className='py-3 px-4 text-center text-gray-700'>
                  Status
                  <div className='text-xs font-normal text-gray-500'>Health</div>
                </th>
                <th className='py-3 px-4 text-right text-gray-700'>
                  Current Stock
                  <div className='text-xs font-normal text-gray-500'>On Hand</div>
                </th>
                <th className='py-3 px-4 text-right text-gray-700'>
                  Reorder Point
                  <div className='text-xs font-normal text-gray-500'>Trigger Level</div>
                </th>
                <th className='py-3 px-4 text-right text-gray-700'>
                  Safety Stock
                  <div className='text-xs font-normal text-gray-500'>Buffer</div>
                </th>
                <th className='py-3 px-4 text-center text-gray-700'>
                  Action
                  <div className='text-xs font-normal text-gray-500'>Next Step</div>
                </th>
              </tr>
            </thead>
            <tbody className='divide-y'>
              {items.slice(0, 50).map((item, idx) => {
                const status = getInventoryStatus(item);

                return (
                  <tr key={idx} className='hover:bg-gray-50'>
                    <td className='py-3 px-4 font-mono font-semibold text-blue-600'>{item.sku_id}</td>
                    <td className='py-3 px-4 text-gray-700'>{item.product_name || 'Product'}</td>
                    <td className='py-3 px-4 text-center'>
                      {status === 'CRITICAL' && <span className='px-3 py-1 bg-red-100 text-red-800 rounded-full text-xs font-bold'>CRITICAL</span>}
                      {status === 'WARNING' && <span className='px-3 py-1 bg-yellow-100 text-yellow-800 rounded-full text-xs font-bold'>WARNING</span>}
                      {status === 'HEALTHY' && <span className='px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs font-bold'>HEALTHY</span>}
                    </td>
                    <td className='py-3 px-4 text-right font-bold text-lg'>{item.current_stock?.toLocaleString()}</td>
                    <td className='py-3 px-4 text-right text-gray-600'>{item.reorder_point?.toLocaleString()}</td>
                    <td className='py-3 px-4 text-right text-gray-400'>{item.safety_stock?.toLocaleString()}</td>
                    <td className='py-3 px-4 text-center'>
                      {status !== 'HEALTHY' ? (
                        <button className='px-4 py-2 bg-red-600 text-white text-xs font-bold rounded-lg hover:bg-red-700'>
                          ORDER NOW
                        </button>
                      ) : (
                        <span className='text-gray-400'>-</span>
                      )}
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