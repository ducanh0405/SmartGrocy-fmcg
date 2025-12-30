'use client';

interface StoreSelectProps {
  stores: string[];
  selectedStore: string;
  onStoreChange: (store: string) => void;
}

export function StoreSelector({ stores, selectedStore, onStoreChange }: StoreSelectProps) {
  return (
    <div className='flex items-center gap-3'>
      <label className='text-sm font-medium text-gray-700'>
         Store:
      </label>
      <select
        value={selectedStore}
        onChange={(e) => onStoreChange(e.target.value)}
        className='px-4 py-2 border border-gray-300 rounded-lg bg-white text-gray-900 font-medium focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition'
      >
        <option value='all'>All Stores</option>
        {stores.map((store) => (
          <option key={store} value={store}>{store}</option>
        ))}
      </select>
    </div>
  );
}