'use client';
import { useState, useEffect } from 'react';
import { useStore } from '@/components/StoreContext';
import Breadcrumb from '@/components/Breadcrumb';
import { ForecastChart } from '@/components/ForecastChart';

interface Forecast {
    store_id: string;
    sku_id: string;
    date: string;
    q_02: number;
    q_50?: number;
    q_98: number;
}

export default function ForecastsPage() {
    const { selectedStore } = useStore();
    const [forecasts, setForecasts] = useState<Forecast[]>([]);
    const [loading, setLoading] = useState(true);
    const [selectedSKU, setSelectedSKU] = useState<string>('');

    useEffect(() => {
        if (!selectedStore) return;

        setLoading(true);
        fetch('/api/forecasts')
            .then(res => res.json())
            .then(data => {
                if (data.success && data.data) {
                    const storeForecasts = data.data.filter((f: Forecast) =>
                        f.store_id === selectedStore.id
                    );
                    setForecasts(storeForecasts);
                }
                setLoading(false);
            })
            .catch(() => setLoading(false));
    }, [selectedStore]);

    if (loading) {
        return (
            <div className='flex items-center justify-center min-h-screen'>
                <div className='text-center'>
                    <div className='text-5xl mb-4'>⏳</div>
                    <div className='text-xl text-gray-700'>Loading forecasts...</div>
                </div>
            </div>
        );
    }

    const totalForecasts = forecasts.length;
    const avgExpected = forecasts.length > 0
        ? Math.round(forecasts.reduce((sum, f) => sum + (f.q_50 || (f.q_02 + f.q_98) / 2), 0) / totalForecasts)
        : 0;
    const uniqueProducts = Array.from(new Set(forecasts.map(f => f.sku_id))).length;

    // Get unique SKUs and auto-select first one
    const uniqueSKUs = Array.from(new Set(forecasts.map(f => f.sku_id))).sort();
    if (!selectedSKU && uniqueSKUs.length > 0) {
        setSelectedSKU(uniqueSKUs[0]);
    }

    // Prepare chart data for selected SKU
    const selectedSKUForecasts = forecasts
        .filter(f => f.sku_id === selectedSKU)
        .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

    const chartData = selectedSKUForecasts.map(f => ({
        date: new Date(f.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        prediction: f.q_50 || Math.round((f.q_02 + f.q_98) / 2),
        lower: Math.round(f.q_02),
        upper: Math.round(f.q_98)
    }));

    // Filter table data based on selected SKU
    const tableForecasts = selectedSKU === 'ALL'
        ? forecasts.slice(0, 50)
        : forecasts.filter(f => f.sku_id === selectedSKU).slice(0, 30);

    return (
        <div className='space-y-6'>
            <Breadcrumb />
            {/* Header with Store Context */}
            <div className='bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl p-6 text-white'>
                <h1 className='text-3xl font-bold'>📈 Demand Forecasts</h1>
                <p className='text-blue-100 mt-2'>
                    Sales predictions for <span className='font-bold bg-white/20 px-2 py-1 rounded'>{selectedStore?.name}</span>
                </p>
            </div>

            {/* Summary Cards */}
            <div className='grid grid-cols-1 md:grid-cols-3 gap-4'>
                <div className='card bg-blue-50 border-l-4 border-blue-500'>
                    <div className='text-sm text-blue-700 font-medium'>Total Forecasts</div>
                    <div className='text-3xl font-bold text-blue-900 mt-1'>{totalForecasts}</div>
                    <div className='text-xs text-blue-600 mt-1'>Tracked products</div>
                </div>
                <div className='card bg-green-50 border-l-4 border-green-500'>
                    <div className='text-sm text-green-700 font-medium'>Expected Sales (Avg)</div>
                    <div className='text-3xl font-bold text-green-900 mt-1'>{avgExpected.toLocaleString()}</div>
                    <div className='text-xs text-green-600 mt-1'>Units/day (average)</div>
                </div>
                <div className='card bg-purple-50 border-l-4 border-purple-500'>
                    <div className='text-sm text-purple-700 font-medium'>Unique Products</div>
                    <div className='text-3xl font-bold text-purple-900 mt-1'>{uniqueProducts}</div>
                    <div className='text-xs text-purple-600 mt-1'>Different SKU codes</div>
                </div>
            </div>

            {/* 30-Day Forecast Chart with SKU Selector */}
            <div className='card'>
                <div className='flex items-center justify-between mb-4'>
                    <h3 className='text-lg font-bold text-gray-900 flex items-center gap-2'>
                        <span>📊</span>
                        <span>30-Day Demand Forecast</span>
                    </h3>
                    <div className='flex items-center gap-3'>
                        <label className='text-sm font-medium text-gray-700'>Select Product:</label>
                        <select
                            value={selectedSKU}
                            onChange={(e) => setSelectedSKU(e.target.value)}
                            className='px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white text-gray-900 font-mono'
                        >
                            <option value="ALL">📋 All Products</option>
                            {uniqueSKUs.map(sku => (
                                <option key={sku} value={sku}>{sku}</option>
                            ))}
                        </select>
                    </div>
                </div>


                {selectedSKU === 'ALL' ? (
                    <div className='text-center py-12 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg'>
                        <div className='text-5xl mb-3'>📊</div>
                        <div className='text-lg font-medium text-gray-800 mb-2'>Select a specific product to view its 30-day forecast</div>
                        <div className='text-sm text-gray-600'>Choose a SKU from the dropdown above to see the demand trend</div>
                    </div>
                ) : chartData.length > 0 ? (
                    <ForecastChart data={chartData} />
                ) : (
                    <div className='text-center py-12 text-gray-500'>
                        <div className='text-4xl mb-2'>📈</div>
                        <div>No forecast data available for {selectedSKU}</div>
                    </div>
                )}

                <div className='mt-4 p-3 bg-blue-50 rounded-lg'>
                    <div className='text-sm text-blue-900'>
                        <strong>Chart Legend:</strong>
                        <span className='ml-2'>Blue Line = Most Likely Forecast</span>
                        <span className='ml-3'>Light Blue Area = Confidence Range (Conservative to Optimistic)</span>
                    </div>
                </div>
            </div>



            {/* Filtered Forecast Table */}
            <div className='card'>
                <div className='flex items-center justify-between mb-4'>
                    <h3 className='text-lg font-bold text-gray-900 flex items-center gap-2'>
                        <span>📋</span>
                        <span>Detailed Forecast Table</span>
                        {selectedSKU !== 'ALL' && (
                            <span className='text-sm font-normal bg-blue-100 text-blue-700 px-3 py-1 rounded-full'>
                                Filtered: {selectedSKU}
                            </span>
                        )}
                    </h3>
                    <span className='text-sm text-gray-500'>
                        Showing {tableForecasts.length} forecast{tableForecasts.length !== 1 ? 's' : ''}
                    </span>
                </div>

                <div className='overflow-x-auto'>
                    <table className='w-full text-sm'>
                        <thead className='bg-gray-100 border-y border-gray-200'>
                            <tr>
                                <th className='py-3 px-4 text-left font-semibold text-gray-700'>
                                    Product Code
                                    <div className='text-xs font-normal text-gray-500'>SKU ID</div>
                                </th>
                                <th className='py-3 px-4 text-left font-semibold text-gray-700'>
                                    Forecast Date
                                    <div className='text-xs font-normal text-gray-500'>Date</div>
                                </th>
                                <th className='py-3 px-4 text-right font-semibold text-gray-700'>
                                    Conservative
                                    <div className='text-xs font-normal text-gray-500'>Minimum Expected</div>
                                </th>
                                <th className='py-3 px-4 text-right font-semibold text-gray-700 bg-green-50'>
                                    Expected
                                    <div className='text-xs font-normal text-gray-500'>Most Likely</div>
                                </th>
                                <th className='py-3 px-4 text-right font-semibold text-gray-700'>
                                    Optimistic
                                    <div className='text-xs font-normal text-gray-500'>Maximum Expected</div>
                                </th>
                            </tr>
                        </thead>
                        <tbody className='divide-y divide-gray-200'>
                            {tableForecasts.map((forecast, idx) => {
                                const expected = forecast.q_50 || Math.round((forecast.q_02 + forecast.q_98) / 2);

                                return (
                                    <tr key={idx} className='hover:bg-gray-50 transition'>
                                        <td className='py-3 px-4 font-mono text-blue-600 font-semibold'>
                                            {forecast.sku_id}
                                        </td>
                                        <td className='py-3 px-4 text-gray-600'>
                                            {new Date(forecast.date).toLocaleDateString('en-US')}
                                        </td>
                                        <td className='py-3 px-4 text-right text-orange-700 font-medium'>
                                            {Math.round(forecast.q_02).toLocaleString()}
                                        </td>
                                        <td className='py-3 px-4 text-right bg-green-50'>
                                            <span className='text-green-900 font-bold text-base'>
                                                {expected.toLocaleString()}
                                            </span>
                                        </td>
                                        <td className='py-3 px-4 text-right text-blue-700 font-medium'>
                                            {Math.round(forecast.q_98).toLocaleString()}
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>

                {selectedSKU === 'ALL' && tableForecasts.length >= 50 && (
                    <div className='mt-4 text-center text-sm text-gray-500'>
                        Showing first 50 products. Select a specific SKU above to see all its forecasts.
                    </div>
                )}

                {selectedSKU !== 'ALL' && tableForecasts.length === 0 && (
                    <div className='mt-4 text-center text-sm text-gray-500 py-8'>
                        <div className='text-3xl mb-2'>🔍</div>
                        No forecast data available for {selectedSKU}
                    </div>
                )}
            </div>

            {/* Quick Actions */}
            <div className='flex gap-3'>
                <a href='/inventory' className='px-6 py-3 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition'>
                    View Inventory →
                </a>
                <a href='/pricing' className='px-6 py-3 bg-green-600 text-white font-medium rounded-lg hover:bg-green-700 transition'>
                    Pricing Strategy →
                </a>
                <a href='/stores' className='px-6 py-3 border-2 border-gray-300 text-gray-700 font-medium rounded-lg hover:bg-gray-50 transition'>
                    Change Store
                </a>
            </div>
        </div>
    );
}
