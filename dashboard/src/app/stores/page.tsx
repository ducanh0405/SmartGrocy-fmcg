'use client';

import { useStore } from '@/components/StoreContext';
import { useRouter } from 'next/navigation';

export default function StoresPage() {
  const { selectedStore, setSelectedStore, allStores } = useStore();
  const router = useRouter();

  const handleSelectStore = (store: any) => {
    setSelectedStore(store);
  };

  return (
    <div className='space-y-6'>
      <div className='text-center max-w-2xl mx-auto mb-10'>
        <h1 className='text-3xl font-bold text-gray-900'>🏪 Choose A Store</h1>
        <p className='text-gray-500 mt-2'>
          Please select a store to view its specific sales forecasts, inventory status, and pricing recommendations.
        </p>
      </div>

      {/* Currently Selected */}
      {selectedStore && (
        <div className='bg-blue-50 border border-blue-200 rounded-xl p-6 mb-8 flex items-center justify-between max-w-4xl mx-auto'>
          <div className='flex items-center gap-4'>
            <div className='w-12 h-12 bg-blue-600 rounded-full flex items-center justify-center text-white text-2xl'>
              📍
            </div>
            <div>
              <h2 className='text-xl font-bold text-blue-900'>{selectedStore.name}</h2>
              <p className='text-blue-700'>Currently Active Store</p>
            </div>
          </div>
          <button
            onClick={() => router.push('/')}
            className='px-6 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition'
          >
            Go to Dashboard &rarr;
          </button>
        </div>
      )}

      {/* Store Grid */}
      <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6'>
        {allStores.map((store) => (
          <div
            key={store.id}
            onClick={() => handleSelectStore(store)}
            className={`
              relative cursor-pointer group bg-white rounded-xl p-6 shadow-sm border-2 transition-all duration-200
              ${selectedStore?.id === store.id
                ? 'border-blue-500 ring-4 ring-blue-50'
                : 'border-transparent hover:border-gray-200 hover:shadow-md'
              }
            `}
          >
            <div className='flex items-center justify-between'>
              <div className='flex items-center gap-4'>
                <div className={`
                  w-10 h-10 rounded-lg flex items-center justify-center text-lg font-bold
                  ${selectedStore?.id === store.id ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-500 group-hover:bg-gray-200'}
                `}>
                  {store.id.replace('STORE', '')}
                </div>
                <div>
                  <h3 className={`font-semibold ${selectedStore?.id === store.id ? 'text-blue-900' : 'text-gray-900'}`}>
                    {store.name}
                  </h3>
                  <p className='text-sm text-gray-500'>{store.id}</p>
                </div>
              </div>
              {selectedStore?.id === store.id && (
                <div className='text-blue-500'>
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}