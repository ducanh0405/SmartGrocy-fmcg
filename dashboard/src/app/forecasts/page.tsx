'use client';
import { useState, useEffect } from 'react';
import { useStore } from '@/components/StoreContext';
import Breadcrumb from '@/components/Breadcrumb';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Area, ComposedChart } from 'recharts';

// SKU Chart Component
function SKUChart({ forecasts }: { forecasts: Forecast[] }) {
    const uniqueSKUs = Array.from(new Set(forecasts.map(f => f.sku_id))).sort();
    const [selectedSKU, setSelectedSKU] = useState(uniqueSKUs[0] || '');

    // Filter forecasts for selected SKU and sort by date
    const skuForecasts = forecasts
        .filter(f => f.sku_id === selectedSKU)
        .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
        .map(f => ({
            date: new Date(f.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
            conservative: Math.round(f.q_02),
            expected: f.q_50 || Math.round((f.q_02 + f.q_98) / 2),
            optimistic: Math.round(f.q_98),
        }));

    return (
        <div>
            {/* SKU Selector */}
            <select
                value={selectedSKU}
                onChange={(e) => setSelectedSKU(e.target.value)}
                className='w-full md:w-96 px-4 py-3 border-2 border-gray-300 rounded-lg focus:border-blue-500 focus:outline-none font-mono text-sm bg-white'
            >
                {uniqueSKUs.map(sku => (
                    <option key={sku} value={sku}>{sku}</option>
                ))}
            </select>

            {/* Chart */}
            {skuForecasts.length > 0 ? (
                <div className='mt-6 bg-gray-50 p-4 rounded-lg border border-gray-200'>
                    <div className='text-sm font-medium text-gray-700 mb-4'>
                        Forecast for <span className='font-mono text-blue-600 font-bold'>{selectedSKU}</span>
                    </div>
                    <ResponsiveContainer width='100%' height={400}>
                        <ComposedChart data={skuForecasts} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                            <defs>
                                <linearGradient id='confidenceArea' x1='0' y1='0' x2='0' y2='1'>
                                    <stop offset='5%' stopColor='#3b82f6' stopOpacity={0.1} />
                                    <stop offset='95%' stopColor='#3b82f6' stopOpacity={0.05} />
                                </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray='3 3' stroke='#e5e7eb' />
                            <XAxis
                                dataKey='date'
                                tick={{ fill: '#6b7280', fontSize: 12 }}
                                angle={-45}
                                textAnchor='end'
                                height={80}
                            />
                            <YAxis tick={{ fill: '#6b7280', fontSize: 12 }} />
                            <Tooltip
                                contentStyle={{
                                    backgroundColor: 'white',
                                    border: '1px solid #e5e7eb',
                                    borderRadius: '8px',
                                    padding: '12px'
                                }}
                            />
                            <Legend wrapperStyle={{ paddingTop: '20px' }} />

                            {/* Confidence interval area */}
                            <Area
                                type='monotone'
                                dataKey='conservative'
                                stackId='1'
                                stroke='none'
                                fill='url(#confidenceArea)'
                                name='Min-Max Range'
                            />
                            <Area
                                type='monotone'
                                dataKey='optimistic'
                                stackId='1'
                                stroke='none'
                                fill='url(#confidenceArea)'
                            />

                            {/* Lines */}
                            <Line
                                type='monotone'
                                dataKey='conservative'
                                stroke='#f97316'
                                strokeWidth={2}
                                dot={{ fill: '#f97316', r: 4 }}
                                name='Conservative (Q02)'
                            />
                            <Line
                                type='monotone'
                                dataKey='expected'
                                stroke='#10b981'
                                strokeWidth={3}
                                dot={{ fill: '#10b981', r: 5 }}
                                name='Expected (Q50)'
                            />
                            <Line
                                type='monotone'
                                dataKey='optimistic'
                                stroke='#3b82f6'
                                strokeWidth={2}
                                dot={{ fill: '#3b82f6', r: 4 }}
                                name='Optimistic (Q98)'
                            />
                        </ComposedChart>
                    </ResponsiveContainer>

                    {/* Legend Info */}
                    <div className='mt-4 grid grid-cols-3 gap-3 text-xs'>
                        <div className='flex items-center gap-2'>
                            <div className='w-3 h-3 rounded-full bg-orange-500'></div>
                            <span className='text-gray-600'>Conservative: Min expected (2% chance lower)</span>
                        </div>
                        <div className='flex items-center gap-2'>
                            <div className='w-3 h-3 rounded-full bg-green-500'></div>
                            <span className='text-gray-600'>Expected: Most likely sales (median)</span>
                        </div>
                        <div className='flex items-center gap-2'>
                            <div className='w-3 h-3 rounded-full bg-blue-500'></div>
                            <span className='text-gray-600'>Optimistic: Max expected (2% chance higher)</span>
                        </div>
                    </div>
                </div>
            ) : (
                <div className='mt-6 text-center text-gray-500 py-8'>
                    No forecast data available for this SKU
                </div>
            )}
        </div>
    );
}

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
                    setForecasts(storeForecasts.slice(0, 50));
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

            {/* Explanation Box */}
            <div className='card bg-amber-50 border-l-4 border-amber-500'>
                <div className='flex items-start gap-3'>
                    <div className='text-2xl'>💡</div>
                    <div>
                        <div className='font-bold text-amber-900 mb-1'>How to Read Forecast Table:</div>
                        <div className='text-sm text-amber-800 space-y-1'>
                            <div>• <strong>Conservative</strong>: Minimum expected sales (2% chance of being lower)</div>
                            <div>• <strong>Expected</strong>: Most likely sales volume (median value)</div>
                            <div>• <strong>Optimistic</strong>: Maximum potential sales (2% chance of being higher)</div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Interactive Forecast Chart */}
            <div className='card'>
                <h3 className='text-lg font-bold text-gray-900 mb-4 flex items-center gap-2'>
                    <span>📊</span>
                    <span>Forecast Visualization</span>
                    <span className='text-sm font-normal text-gray-500'>({uniqueProducts} products)</span>
                </h3>

                {/* SKU Selector */}
                <div className='mb-6'>
                    <label className='block text-sm font-medium text-gray-700 mb-2'>
                        Select Product (SKU):
                    </label>
                    <SKUChart forecasts={forecasts} />
                </div>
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
