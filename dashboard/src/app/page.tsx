'use client';

import { useEffect, useState } from 'react';
import { useStore } from '@/components/StoreContext';
import { useRouter } from 'next/navigation';

export default function Home() {
  const { selectedStore } = useStore();
  const router = useRouter();

  // Redirect if no store selected
  useEffect(() => {
    if (!selectedStore) {
      router.push('/stores');
    }
  }, [selectedStore, router]);

  if (!selectedStore) return null;

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-blue-600 to-indigo-700 rounded-2xl p-8 text-white shadow-xl relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-3xl font-bold mb-2">Welcome Back 👋</h1>
          <p className="text-blue-100 text-lg mb-6">
            Here's what's happening at <span className="font-bold text-white bg-white/20 px-2 py-1 rounded">{selectedStore.name}</span> today.
          </p>
          <div className="flex gap-4">
            <a href="/forecasts" className="px-6 py-2 bg-white text-blue-600 font-semibold rounded-lg hover:bg-blue-50 transition">
              View Forecasts
            </a>
            <a href="/inventory" className="px-6 py-2 bg-blue-500/30 text-white font-semibold rounded-lg hover:bg-blue-500/40 transition">
              Manage Inventory
            </a>
          </div>
        </div>

        {/* Decorative Circles */}
        <div className="absolute top-0 right-0 -mt-10 -mr-10 w-64 h-64 bg-white/10 rounded-full blur-3xl"></div>
        <div className="absolute bottom-0 left-0 -mb-10 -ml-10 w-48 h-48 bg-blue-500/20 rounded-full blur-2xl"></div>
      </div>

      {/* Quick Access Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <a href="/forecasts" className="group block bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition">
          <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center text-2xl mb-4 group-hover:bg-blue-600 group-hover:text-white transition">
            📈
          </div>
          <h3 className="text-xl font-bold text-gray-900 mb-2">Demand Forecasts</h3>
          <p className="text-gray-500 text-sm">View predicted sales (Conservative vs Optimistic) for the next 30 days.</p>
        </a>

        <a href="/pricing" className="group block bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition">
          <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center text-2xl mb-4 group-hover:bg-green-600 group-hover:text-white transition">
            🏷️
          </div>
          <h3 className="text-xl font-bold text-gray-900 mb-2">Dynamic Pricing</h3>
          <p className="text-gray-500 text-sm">Optimize prices based on demand elasticity and competitor data.</p>
        </a>

        <a href="/inventory" className="group block bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition">
          <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center text-2xl mb-4 group-hover:bg-purple-600 group-hover:text-white transition">
            📦
          </div>
          <h3 className="text-xl font-bold text-gray-900 mb-2">Inventory Management</h3>
          <p className="text-gray-500 text-sm">Track stock levels, reorder points, and reduce stockout risks.</p>
        </a>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-bold text-gray-900">Current Store Config</h3>
          <a href="/stores" className="text-blue-600 hover:text-blue-700 text-sm font-medium">Change Store &rarr;</a>
        </div>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div className="p-3 bg-gray-50 rounded-lg">
            <span className="text-gray-500 block">Store ID</span>
            <span className="font-mono font-medium text-gray-900">{selectedStore.id}</span>
          </div>
          <div className="p-3 bg-gray-50 rounded-lg">
            <span className="text-gray-500 block">Region</span>
            <span className="font-medium text-gray-900">{selectedStore.name.split(' - ')[1]}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
