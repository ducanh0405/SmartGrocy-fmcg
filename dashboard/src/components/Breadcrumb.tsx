'use client';

import { useStore } from './StoreContext';
import { usePathname } from 'next/navigation';
import Link from 'next/link';

export default function Breadcrumb() {
    const { selectedStore } = useStore();
    const pathname = usePathname();

    const pageNames: Record<string, string> = {
        '/': 'Overview Dashboard',
        '/forecasts': 'Demand Forecasts',
        '/inventory': 'Inventory Management',
        '/pricing': 'Pricing Strategy',
        '/market-basket': 'Basket Analysis',
        '/analytics': 'Advanced Analytics',
        '/stores': 'Store Selection',
    };

    if (!selectedStore || pathname === '/stores') return null;

    return (
        <div className="flex items-center gap-2 text-sm text-gray-600 mb-4 px-1">
            <Link href="/stores" className="hover:text-blue-600 transition">
                🏪 {selectedStore.name}
            </Link>
            <span className="text-gray-400">/</span>
            <span className="font-medium text-gray-900">{pageNames[pathname] || 'Dashboard'}</span>
        </div>
    );
}
