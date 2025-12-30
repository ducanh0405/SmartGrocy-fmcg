'use client';
import { useState, useEffect } from 'react';
import { KPICards } from '@/components/KPICards';
import { ChannelChart } from '@/components/ChannelChart';
import { InventoryTable } from '@/components/InventoryTable';
import { ForecastChart } from '@/components/ForecastChart';

// Sample data - replace with Supabase fetch
const sampleChannels = [
  { name: 'Hypermarket', revenue: 265132080, share: 54.7, color: '#1976D2' },
  { name: 'E-commerce', revenue: 115518088, share: 23.8, color: '#2196F3' },
  { name: 'Supermarket', revenue: 91210032, share: 18.8, color: '#FF9800' },
  { name: 'Convenience', revenue: 12888497, share: 2.7, color: '#9C27B0' },
];

const sampleKPIs = {
  totalRevenue: 484748697,
  activeAlerts: 24,
  growthRate: 12.5,
  accuracy: 87,
};

const sampleInventory = [
  { sku: 'SKU0001', store: 'STORE0001', stock: 150, reorder: 50, status: 'CRITICAL', action: 'REORDER' },
  { sku: 'SKU0002', store: 'STORE0001', stock: 300, reorder: 0, status: 'OK', action: 'MAINTAIN' },
  { sku: 'SKU0003', store: 'STORE0002', stock: 80, reorder: 100, status: 'WARNING', action: 'REORDER' },
  { sku: 'SKU0004', store: 'STORE0003', stock: 500, reorder: 0, status: 'OK', action: 'MAINTAIN' },
  { sku: 'SKU0005', store: 'STORE0004', stock: 25, reorder: 200, status: 'CRITICAL', action: 'URGENT' },
];

const sampleForecasts = [
  { date: 'Jan', prediction: 4000, lower: 3200, upper: 4800 },
  { date: 'Feb', prediction: 3000, lower: 2400, upper: 3600 },
  { date: 'Mar', prediction: 5000, lower: 4000, upper: 6000 },
  { date: 'Apr', prediction: 4500, lower: 3600, upper: 5400 },
  { date: 'May', prediction: 6000, lower: 4800, upper: 7200 },
  { date: 'Jun', prediction: 5500, lower: 4400, upper: 6600 },
];

export default function Dashboard() {
  return (
    <div className='space-y-6'>
      {/* KPI Cards */}
      <KPICards data={sampleKPIs} />
      
      {/* Charts Row */}
      <div className='grid grid-cols-1 lg:grid-cols-3 gap-6'>
        <div className='lg:col-span-2'>
          <ForecastChart data={sampleForecasts} />
        </div>
        <div>
          <ChannelChart data={sampleChannels} />
        </div>
      </div>
      
      {/* Inventory Section */}
      <InventoryTable data={sampleInventory} />
      
      {/* Footer */}
      <footer className='text-center text-gray-500 text-sm py-4'>
        DataStorm BI Platform | Real-time Analytics via Supabase
      </footer>
    </div>
  );
}
