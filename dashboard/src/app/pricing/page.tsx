'use client';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';

// Sample pricing data
const samplePricing = Array.from({ length: 100 }, (_, i) => ({
  sku_id: `SKU${String(i + 1).padStart(4, '0')}`,
  store_id: `STORE${String((i % 6) + 1).padStart(4, '0')}`,
  current_price: 10 + Math.random() * 90,
  recommended_price: 10 + Math.random() * 90,
  price_change_pct: (Math.random() - 0.5) * 30,
  strategy: ['INCREASE', 'DECREASE', 'MAINTAIN'][Math.floor(Math.random() * 3)],
  confidence: 0.6 + Math.random() * 0.4,
  reason: ['Market demand', 'Competition', 'Cost optimization'][Math.floor(Math.random() * 3)]
}));

export default function PricingPage() {
  const strategies = samplePricing.reduce((acc, item) => {
    acc[item.strategy] = (acc[item.strategy] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const strategyData = Object.entries(strategies).map(([name, count]) => ({
    name,
    count,
    color: name === 'INCREASE' ? '#4CAF50' : name === 'DECREASE' ? '#F44336' : '#9E9E9E'
  }));

  const avgConfidence = (samplePricing.reduce((sum, p) => sum + p.confidence, 0) / samplePricing.length * 100).toFixed(1);

  return (
    <div className='space-y-6'>
      <div>
        <h1 className='text-3xl font-bold text-gray-900'>Dynamic Pricing Strategy</h1>
        <p className='text-gray-500 mt-1'>AI-powered price optimization recommendations</p>
      </div>

      {/* KPI Cards */}
      <div className='grid grid-cols-1 md:grid-cols-3 gap-4'>
        <div className='card border-l-4 border-blue-500'>
          <div className='text-sm text-gray-500'>Total Items</div>
          <div className='text-3xl font-bold text-blue-600 mt-1'>{samplePricing.length}</div>
        </div>
        <div className='card border-l-4 border-green-500'>
          <div className='text-sm text-gray-500'>Avg Confidence</div>
          <div className='text-3xl font-bold text-green-600 mt-1'>{avgConfidence}%</div>
        </div>
        <div className='card border-l-4 border-orange-500'>
          <div className='text-sm text-gray-500'>Strategies</div>
          <div className='text-3xl font-bold text-orange-600 mt-1'>{Object.keys(strategies).length}</div>
        </div>
      </div>

      {/* Strategy Chart */}
      <div className='card'>
        <h3 className='section-title'>Strategy Distribution</h3>
        <ResponsiveContainer width='100%' height={300}>
          <PieChart>
            <Pie
              data={strategyData}
              dataKey='count'
              nameKey='name'
              cx='50%'
              cy='50%'
              outerRadius={100}
              label={({ name, count }) => `${name}: ${count}`}
            >
              {strategyData.map((entry, index) => (
                <Cell key={index} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* Table */}
      <div className='card'>
        <h3 className='section-title'>Pricing Recommendations</h3>
        <div className='overflow-x-auto'>
          <table className='w-full'>
            <thead>
              <tr className='text-left text-sm text-gray-500 border-b'>
                <th className='pb-3 font-medium'>SKU</th>
                <th className='pb-3 font-medium'>Store</th>
                <th className='pb-3 font-medium text-right'>Current</th>
                <th className='pb-3 font-medium text-right'>Recommended</th>
                <th className='pb-3 font-medium text-right'>Change</th>
                <th className='pb-3 font-medium'>Strategy</th>
              </tr>
            </thead>
            <tbody>
              {samplePricing.slice(0, 20).map((item, idx) => (
                <tr key={idx} className='border-b hover:bg-gray-50'>
                  <td className='py-3 font-mono text-sm'>{item.sku_id}</td>
                  <td className='py-3 text-sm'>{item.store_id}</td>
                  <td className='py-3 text-right'>${item.current_price.toFixed(2)}</td>
                  <td className='py-3 text-right font-bold'>${item.recommended_price.toFixed(2)}</td>
                  <td className='py-3 text-right'>
                    <span className={item.price_change_pct > 0 ? 'text-green-600' : 'text-red-600'}>
                      {item.price_change_pct > 0 ? '+' : ''}{item.price_change_pct.toFixed(1)}%
                    </span>
                  </td>
                  <td className='py-3'>
                    <span className={
                      item.strategy === 'INCREASE' ? 'badge-success' :
                      item.strategy === 'DECREASE' ? 'badge-critical' : 'badge-warning'
                    }>{item.strategy}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}