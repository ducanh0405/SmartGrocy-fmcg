'use client';
import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesionGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface Forecast {
    store_id: string;
    sku_id: string;
    date: string;
    q_02: number;
    q_50?: number;
    q_98: number;
}

export default function ForecastsPage() {
    const [forecasts, setForecasts] = useState<Forecast[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    // Fetch real data from API
    useEffect(() => {
        setLoading(true);
        fetch('/api/forecasts')
            .then(res => res.json())
            .then(data => {
                if (data.success && data.data) {
                    console.log(`✅ Loaded ${data.data.length} forecasts from API`);
                    setForecasts(data.data.slice(0, 200)); // Take first 200
                } else {
                    setError('No data available');
                }
                setLoading(false);
            })
            .catch(err => {
                console.error('API Error:', err);
                setError('Failed to load forecast data');
                setLoading(false);
            });
    }, []);

    if (loading) {
        return (
            <div className='flex items-center justify-center min-h-screen'>
                <div className='text-center'>
                    <div className='text-6xl mb-4'>⏳</div>
                    <div className='text-2xl text-gray-700 font-semibold'>Loading Real Forecast Data...</div>
                    <div className='text-gray-500 mt-2'>Fetching from pipeline JSON files</div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className='flex items-center justify-center min-h-screen'>
                <div className='text-center'>
                    <div className='text-6xl mb-4'>❌</div>
                    <div className='text-2xl text-red-600 font-semibold'>{error}</div>
                    <div className='text-gray-500 mt-2'>Check API route: /api/forecasts</div>
                </div>
            </div>
        );
    }

    // Calculate stats from real data
    const totalForecasts = forecasts.length;
    const avgQ50 = forecasts.length > 0
        ? Math.round(forecasts.reduce((sum, f) => sum + (f.q_50 || (f.q_02 + f.q_98) / 2), 0) / totalForecasts)
        : 0;
    const avgSpread = forecasts.length > 0
        ? Math.round(forecasts.reduce((sum, f) => sum + Math.abs(f.q_98 - f.q_02), 0) / totalForecasts)
        : 0;
    const uniqueSkus = Array.from(new Set(forecasts.map(f => f.sku_id))).length;
    const uniqueStores = Array.from(new Set(forecasts.map(f => f.store_id))).length;

    return (
        <div className='space-y-6'>
            {/* Header */}
            <div>
                <h1 className='text-3xl font-bold text-gray-900'>📈 Demand Forecasts</h1>
                <p className='text-gray-500 mt-1'>Real data from pipeline - {totalForecasts.toLocaleString()} predictions loaded</p>
            </div>

            {/* Stats Cards */}
            <div className='grid grid-cols-1 md:grid-cols-4 gap-4'>
                <div className='card bg-gradient-to-br from-blue-50 to-blue-100 border-l-4 border-blue-500'>
                    <div className='text-sm text-blue-700 font-medium'>Total Forecasts</div>
                    <div className='text-3xl font-bold text-blue-900 mt-1'>{totalForecasts.toLocaleString()}</div>
                    <div className='text-xs text-blue-600 mt-1'>✅ Real pipeline data</div>
                </div>
                <div className='card bg-gradient-to-br from-green-50 to-green-100 border-l-4 border-green-500'>
                    <div className='text-sm text-green-700 font-medium'>Avg Prediction</div>
                    <div className='text-3xl font-bold text-green-900 mt-1'>{avgQ50.toLocaleString()}</div>
                    <div className='text-xs text-green-600 mt-1'>Units (median Q50)</div>
                </div>
                <div className='card bg-gradient-to-br from-purple-50 to-purple-100 border-l-4 border-purple-500'>
                    <div className='text-sm text-purple-700 font-medium'>SKUs Covered</div>
                    <div className='text-3xl font-bold text-purple-900 mt-1'>{uniqueSkus}</div>
                    <div className='text-xs text-purple-600 mt-1'>{uniqueStores} stores</div>
                </div>
                <div className='card bg-gradient-to-br from-orange-50 to-orange-100 border-l-4 border-orange-500'>
                    <div className='text-sm text-orange-700 font-medium'>Avg Spread</div>
                    <div className='text-3xl font-bold text-orange-900 mt-1'>{avgSpread.toLocaleString()}</div>
                    <div className='text-xs text-orange-600 mt-1'>Q98 - Q02 range</div>
                </div>
            </div>

            {/* Real Data Info */}
            <div className='card bg-gradient-to-r from-indigo-600 to-purple-600 text-white'>
                <div className='flex items-center gap-4'>
                    <div className='text-5xl'>🎯</div>
                    <div>
                        <h3 className='text-2xl font-bold'>Live Data from Pipeline</h3>
                        <div className='mt-2 text-indigo-100'>
                            Showing <strong>{totalForecasts}</strong> real forecasts across <strong>{uniqueSkus} SKUs</strong> and <strong>{uniqueStores} stores</strong>
                        </div>
                        <div className='mt-1 text-sm text-indigo-200'>
                            Source: data/5_business/demand_forecasts.json via /api/forecasts
                        </div>
                    </div>
                </div>
            </div>

            {/* Forecast Table - Showing real data */}
            <div className='card'>
                <h3 className='section-title'>📊 Top 100 Forecasts (Real Data)</h3>
                <div className='overflow-x-auto'>
                    <table className='w-full'>
                        <thead>
                            <tr className='text-left text-sm text-gray-500 border-b'>
                                <th className='pb-3 font-medium'>SKU ID</th>
                                <th className='pb-3 font-medium'>Store</th>
                                <th className='pb-3 font-medium'>Date</th>
                                <th className='pb-3 font-medium text-right'>Median (Q50)</th>
                                <th className='pb-3 font-medium text-right'>Lower (Q02)</th>
                                <th className='pb-3 font-medium text-right'>Upper (Q98)</th>
                                <th className='pb-3 font-medium'>Spread</th>
                            </tr>
                        </thead>
                        <tbody>
                            {forecasts.slice(0, 100).map((forecast, idx) => {
                                const median = forecast.q_50 || Math.round((forecast.q_02 + forecast.q_98) / 2);
                                const spread = Math.round(forecast.q_98 - forecast.q_02);
                                const spreadPct = forecast.q_98 > 0 ? ((spread / forecast.q_98) * 100).toFixed(0) : 0;

                                return (
                                    <tr key={idx} className='border-b hover:bg-gray-50'>
                                        <td className='py-3 font-mono text-sm font-semibold text-blue-600'>{forecast.sku_id}</td>
                                        <td className='py-3 text-sm'>{forecast.store_id}</td>
                                        <td className='py-3 text-sm text-gray-600'>{forecast.date.split('T')[0]}</td>
                                        <td className='py-3 text-right font-bold text-lg'>{median.toLocaleString()}</td>
                                        <td className='py-3 text-right text-gray-600'>{Math.round(forecast.q_02).toLocaleString()}</td>
                                        <td className='py-3 text-right text-gray-600'>{Math.round(forecast.q_98).toLocaleString()}</td>
                                        <td className='py-3'>
                                            <div className='flex items-center gap-2'>
                                                <div className='w-24 bg-gray-200 rounded-full h-2'>
                                                    <div
                                                        className='bg-gradient-to-r from-green-400 to-blue-500 h-2 rounded-full'
                                                        style={{ width: `${Math.min(100, Number(spreadPct))}%` }}
                                                    ></div>
                                                </div>
                                                <span className='text-xs text-gray-500'>{spreadPct}%</span>
                                            </div>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Footer Note */}
            <div className='text-center text-sm text-gray-500 py-4'>
                ✅ Displaying real forecast data from FMCG sales pipeline  |  Total: {totalForecasts.toLocaleString()} predictions
            </div>
        </div>
    );
}
