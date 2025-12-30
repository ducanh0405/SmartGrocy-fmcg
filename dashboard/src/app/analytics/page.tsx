'use client';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, ScatterChart, Scatter } from 'recharts';

const abcXyzData = [
  { segment: 'AX', value: 12, color: '#0D47A1', description: 'High value, stable' },
  { segment: 'AY', value: 18, color: '#1976D2', description: 'High value, variable' },
  { segment: 'AZ', value: 5, color: '#42A5F5', description: 'High value, erratic' },
  { segment: 'BX', value: 15, color: '#1565C0', description: 'Medium value, stable' },
  { segment: 'BY', value: 20, color: '#64B5F6', description: 'Medium value, variable' },
  { segment: 'BZ', value: 8, color: '#90CAF9', description: 'Medium value, erratic' },
  { segment: 'CX', value: 7, color: '#BBDEFB', description: 'Low value, stable' },
  { segment: 'CY', value: 10, color: '#E3F2FD', description: 'Low value, variable' },
  { segment: 'CZ', value: 5, color: '#F5F5F5', description: 'Low value, erratic' },
];

const customerSegments = [
  { name: 'Champions', value: 15, color: '#4CAF50' },
  { name: 'Loyal', value: 25, color: '#2196F3' },
  { name: 'At Risk', value: 30, color: '#FF9800' },
  { name: 'Need Attention', value: 30, color: '#F44336' },
];

const weatherImpact = [
  { category: 'Beverages', noRain: 67, light: 68, moderate: 67, heavy: 72 },
  { category: 'Snacks', noRain: 64, light: 63, moderate: 64, heavy: 68 },
  { category: 'Dairy', noRain: 53, light: 52, moderate: 53, heavy: 52 },
  { category: 'Home Care', noRain: 53, light: 52, moderate: 53, heavy: 51 },
  { category: 'Personal Care', noRain: 54, light: 54, moderate: 55, heavy: 55 },
];

const geoData = [
  { city: 'Warsaw', cluster: 0, demand: 95, stores: 1 },
  { city: 'Milan', cluster: 1, demand: 88, stores: 2 },
  { city: 'Madrid', cluster: 2, demand: 92, stores: 1 },
  { city: 'Berlin', cluster: 3, demand: 90, stores: 2 },
  { city: 'Paris', cluster: 4, demand: 87, stores: 1 },
  { city: 'Amsterdam', cluster: 4, demand: 85, stores: 1 },
  { city: 'Barcelona', cluster: 5, demand: 89, stores: 2 },
  { city: 'Rome', cluster: 6, demand: 86, stores: 2 },
  { city: 'Vienna', cluster: 7, demand: 84, stores: 1 },
];

export default function AnalyticsPage() {
  return (
    <div className='space-y-6'>
      {/* Header */}
      <div>
        <h1 className='text-3xl font-bold text-gray-900'>Advanced Analytics</h1>
        <p className='text-gray-500 mt-1'>Deep insights into inventory, customers, and market trends</p>
      </div>

      {/* ABC-XYZ Analysis */}
      <div className='card'>
        <h2 className='text-2xl font-semibold text-gray-800 mb-4'>ABC-XYZ Matrix</h2>
        <p className='text-sm text-gray-600 mb-6'>Inventory classification by value (ABC) and demand variability (XYZ)</p>
        
        <div className='grid grid-cols-3 gap-2'>
          {abcXyzData.map((item) => (
            <div 
              key={item.segment}
              className='p-6 rounded-lg text-center transition hover:scale-105'
              style={{ backgroundColor: item.color, color: item.color === '#F5F5F5' ? '#333' : '#fff' }}
            >
              <div className='text-2xl font-bold'>{item.segment}</div>
              <div className='text-3xl font-bold my-2'>{item.value}%</div>
              <div className='text-xs opacity-90'>{item.description}</div>
            </div>
          ))}
        </div>

        <div className='mt-6 grid grid-cols-2 gap-4 text-sm'>
          <div className='p-4 bg-blue-50 rounded-lg'>
            <div className='font-semibold text-blue-900'>ABC Classification</div>
            <div className='text-blue-700 mt-2'>A (35%): High-value items requiring close monitoring</div>
            <div className='text-blue-700'>B (43%): Medium-value items with standard controls</div>
            <div className='text-blue-700'>C (22%): Low-value items with minimal management</div>
          </div>
          <div className='p-4 bg-green-50 rounded-lg'>
            <div className='font-semibold text-green-900'>XYZ Classification</div>
            <div className='text-green-700 mt-2'>X (34%): Stable demand, easy to forecast</div>
            <div className='text-green-700'>Y (48%): Variable demand, moderate forecasting</div>
            <div className='text-green-700'>Z (18%): Erratic demand, difficult to predict</div>
          </div>
        </div>
      </div>

      {/* Customer & Weather Row */}
      <div className='grid grid-cols-1 lg:grid-cols-2 gap-6'>
        {/* Customer Segmentation */}
        <div className='card'>
          <h3 className='section-title'>Customer Segments (RFM)</h3>
          <ResponsiveContainer width='100%' height={300}>
            <PieChart>
              <Pie
                data={customerSegments}
                dataKey='value'
                nameKey='name'
                cx='50%'
                cy='50%'
                outerRadius={100}
                label={({ name, value }) => `${name} ${value}%`}
              >
                {customerSegments.map((entry, index) => (
                  <Cell key={index} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => `${value}%`} />
            </PieChart>
          </ResponsiveContainer>
          <div className='mt-4 space-y-2 text-sm'>
            {customerSegments.map((seg) => (
              <div key={seg.name} className='flex items-center justify-between'>
                <div className='flex items-center gap-2'>
                  <div className='w-3 h-3 rounded-full' style={{ backgroundColor: seg.color }}></div>
                  <span>{seg.name}</span>
                </div>
                <span className='font-semibold'>{seg.value}% of customers</span>
              </div>
            ))}
          </div>
        </div>

        {/* Weather Impact */}
        <div className='card'>
          <h3 className='section-title'>Weather Impact on Sales</h3>
          <ResponsiveContainer width='100%' height={300}>
            <BarChart data={weatherImpact}>
              <CartesianGrid strokeDasharray='3 3' stroke='#eee' />
              <XAxis dataKey='category' stroke='#888' fontSize={12} />
              <YAxis stroke='#888' fontSize={12} />
              <Tooltip />
              <Legend />
              <Bar dataKey='noRain' fill='#64B5F6' name='No Rain' />
              <Bar dataKey='light' fill='#42A5F5' name='Light Rain' />
              <Bar dataKey='moderate' fill='#2196F3' name='Moderate' />
              <Bar dataKey='heavy' fill='#1976D2' name='Heavy Rain' />
            </BarChart>
          </ResponsiveContainer>
          <div className='mt-4 p-3 bg-blue-50 rounded text-sm text-blue-900'>
            <strong>Key Insight:</strong> Heavy rain increases Beverages sales by 7% vs normal conditions
          </div>
        </div>
      </div>

      {/* Geographic Clusters */}
      <div className='card'>
        <h3 className='section-title'>Geographic Demand Clusters</h3>
        <ResponsiveContainer width='100%' height={350}>
          <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
            <CartesianGrid stroke='#eee' />
            <XAxis type='number' dataKey='cluster' name='Cluster ID' stroke='#888' />
            <YAxis type='number' dataKey='demand' name='Demand Index' stroke='#888' />
            <Tooltip cursor={{ strokeDasharray: '3 3' }} />
            <Scatter name='Cities' data={geoData} fill='#1976D2'>
              {geoData.map((entry, index) => (
                <Cell key={index} fill={['#1976D2', '#2196F3', '#FF9800', '#4CAF50', '#9C27B0', '#F44336', '#00BCD4', '#FFC107'][entry.cluster]} />
              ))}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
        <div className='mt-4 grid grid-cols-3 gap-3'>
          {geoData.slice(0, 9).map((city) => (
            <div key={city.city} className='p-3 bg-gray-50 rounded-lg'>
              <div className='font-semibold text-gray-900'>{city.city}</div>
              <div className='text-sm text-gray-600 mt-1'>
                Cluster {city.cluster}  Demand: {city.demand}  {city.stores} {city.stores === 1 ? 'store' : 'stores'}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* AI Insights */}
      <div className='card bg-gradient-to-r from-blue-50 to-purple-50 border-l-4 border-blue-600'>
        <div className='flex items-start gap-4'>
          <div className='text-4xl'></div>
          <div className='flex-1'>
            <h3 className='text-xl font-semibold text-gray-900 mb-3'>AI-Generated Insights</h3>
            <div className='space-y-3 text-gray-700'>
              <div className='flex gap-3'>
                <div className='text-green-600 font-bold'></div>
                <div>
                  <strong>Opportunity:</strong> Increase Beverages inventory by 15% for heavy rain forecasts in Berlin cluster
                </div>
              </div>
              <div className='flex gap-3'>
                <div className='text-red-600 font-bold'>!</div>
                <div>
                  <strong>Risk Alert:</strong> 30% of customers in "Need Attention" segment - implement retention campaign
                </div>
              </div>
              <div className='flex gap-3'>
                <div className='text-blue-600 font-bold'></div>
                <div>
                  <strong>Recommendation:</strong> Focus inventory management on AX and AY items (daily reviews)
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}