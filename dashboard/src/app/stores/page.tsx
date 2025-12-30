'use client';

import { useStore } from '@/components/StoreContext';
import { useRouter } from 'next/navigation';
import { useState, useEffect } from 'react';

interface StoreSummary {
  revenueToday: number;
  inventory: {
    critical: number;
    warning: number;
    healthy: number;
  };
  status: 'good' | 'warning' | 'critical';
  alerts: string[];
}

export default function StoresPage() {
  const { selectedStore, setSelectedStore, allStores } = useStore();
  const router = useRouter();
  const [summaries, setSummaries] = useState<Record<string, StoreSummary>>({});
  const [loading, setLoading] = useState(true);

  // Fetch summary data for all stores
  useEffect(() => {
    const fetchSummaries = async () => {
      const results: Record<string, StoreSummary> = {};

      for (const store of allStores) {
        try {
          const res = await fetch(`/api/stores/summary?storeId=${store.id}`);
          const data = await res.json();
          if (data.success) {
            results[store.id] = data.data;
          }
        } catch (error) {
          console.error(`Failed to load summary for ${store.id}`, error);
        }
      }

      setSummaries(results);
      setLoading(false);
    };

    fetchSummaries();
  }, [allStores]);

  const handleSelectStore = (store: any) => {
    setSelectedStore(store);
    // Navigate to dashboard after selecting
    setTimeout(() => router.push('/'), 300);
  };

  return (
    <div className='space-y-6'>
      <div className='text-center max-w-2xl mx-auto mb-10'>
        <h1 className='text-3xl font-bold text-gray-900'>🏪 Select Your Store</h1>
        <p className='text-gray-500 mt-2'>
          Choose a store to view its sales forecasts, inventory status, and pricing recommendations.
        </p>
        {selectedStore && (
          <div className='mt-4 inline-flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-700 rounded-full text-sm'>
            <span className='font-semibold'>Currently viewing:</span>
            <span>{selectedStore.name}</span>
          </div>
        )}
      </div>

      {/* Store Grid */}
      <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6'>
        {allStores.map((store) => {
          const isSelected = selectedStore?.id === store.id;
          const summary = summaries[store.id];

          return (
            <div
              key={store.id}
              onClick={() => handleSelectStore(store)}
              className={`
                relative cursor-pointer group bg-white rounded-xl p-6 shadow-sm border-2 transition-all duration-200 hover:shadow-lg
                ${isSelected
                  ? 'border-blue-500 ring-4 ring-blue-50 shadow-md'
                  : 'border-gray-200 hover:border-blue-300'
                }
              `}
            >
              {/* Header */}
              <div className='flex items-start justify-between mb-4'>
                <div className='flex items-center gap-3'>
                  <div className={`
                    w-12 h-12 rounded-lg flex items-center justify-center text-xl font-bold transition
                    ${isSelected ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600 group-hover:bg-blue-50 group-hover:text-blue-600'}
                  `}>
                    🏪
                  </div>
                  <div>
                    <h3 className={`font-bold text-lg ${isSelected ? 'text-blue-900' : 'text-gray-900'}`}>
                      {store.name}
                    </h3>
                    <p className='text-xs text-gray-500 font-mono'>ID: {store.id}</p>
                  </div>
                </div>
                {isSelected && (
                  <div className='text-blue-500'>
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                )}
              </div>

              {/* Mini Dashboard */}
              {loading ? (
                <div className='py-4 text-center text-sm text-gray-400'>Loading stats...</div>
              ) : summary ? (
                <div className='space-y-3 mb-4'>
                  {/* Revenue */}
                  <div className='flex items-center justify-between p-2 bg-green-50 rounded-lg'>
                    <div className='flex items-center gap-2'>
                      <span className='text-lg'>💰</span>
                      <span className='text-xs text-gray-600'>Revenue Today</span>
                    </div>
                    <span className='font-bold text-green-700'>${summary.revenueToday.toLocaleString()}</span>
                  </div>

                  {/* Inventory Status */}
                  <div className='grid grid-cols-3 gap-1 text-center text-xs'>
                    <div className='p-2 bg-red-50 rounded'>
                      <div className='font-bold text-red-700'>{summary.inventory.critical}</div>
                      <div className='text-red-600'>🚨 Critical</div>
                    </div>
                    <div className='p-2 bg-yellow-50 rounded'>
                      <div className='font-bold text-yellow-700'>{summary.inventory.warning}</div>
                      <div className='text-yellow-600'>⚠️ Warning</div>
                    </div>
                    <div className='p-2 bg-green-50 rounded'>
                      <div className='font-bold text-green-700'>{summary.inventory.healthy}</div>
                      <div className='text-green-600'>✅ Healthy</div>
                    </div>
                  </div>

                  {/* Alerts */}
                  {summary.alerts.length > 0 && (
                    <div className='p-2 bg-orange-50 border border-orange-200 rounded-lg'>
                      <div className='flex items-start gap-2'>
                        <span className='text-orange-600 text-sm'>⚡</span>
                        <span className='text-xs text-orange-700 font-medium'>{summary.alerts[0]}</span>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className='py-4 text-center text-sm text-gray-400'>No data available</div>
              )}

              {/* Action Button */}
              <div className='pt-4 border-t border-gray-100'>
                <button className={`
                  w-full py-2 px-4 rounded-lg font-medium text-sm transition
                  ${isSelected
                    ? 'bg-blue-600 text-white hover:bg-blue-700'
                    : 'bg-gray-100 text-gray-700 group-hover:bg-blue-50 group-hover:text-blue-600'
                  }
                `}>
                  {isSelected ? 'Go to Dashboard →' : 'Select Store'}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <div className='text-center mt-8 text-sm text-gray-500'>
        Click any store card to view its dashboard
      </div>
    </div>
  );
}