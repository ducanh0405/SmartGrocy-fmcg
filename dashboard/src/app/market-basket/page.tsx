'use client';

import { useStore } from '@/components/StoreContext';

const basketSummary = {
  total_baskets: 403,
  unique_items: 102,
  frequent_itemsets: 176924,
  association_rules: 106876,
  bundling_opportunities: 7
};

const topRules = [
  {
    antecedent: ['Milk'],
    consequent: ['Bread', 'Eggs'],
    support: 30.8,
    confidence: 66.7,
    lift: 2.17,
    description: 'Customers buying milk often also buy bread and eggs'
  },
  {
    antecedent: ['Bread', 'Eggs'],
    consequent: ['Milk'],
    support: 30.8,
    confidence: 100,
    lift: 2.17,
    description: 'Almost all customers buying bread & eggs also get milk'
  },
  {
    antecedent: ['Coffee'],
    consequent: ['Sugar', 'Creamer'],
    support: 38.5,
    confidence: 83.3,
    lift: 2.17,
    description: 'Strong association between coffee and accompaniments'
  },
  {
    antecedent: ['Chips'],
    consequent: ['Soda', 'Dip'],
    support: 28.2,
    confidence: 72.5,
    lift: 1.95,
    description: 'Snack foods commonly purchased together'
  }
];

export default function MarketBasketPage() {
  const { selectedStore } = useStore();

  return (
    <div className='space-y-6'>
      {/* Header */}
      <div className='bg-gradient-to-r from-pink-600 to-rose-600 rounded-xl p-6 text-white'>
        <h1 className='text-3xl font-bold'>🛒 Market Basket Analysis</h1>
        <p className='text-pink-100 mt-2'>
          Product affinity insights for <span className='font-bold bg-white/20 px-2 py-1 rounded'>{selectedStore?.name}</span>
        </p>
      </div>

      {/* Summary Cards */}
      <div className='grid grid-cols-2 md:grid-cols-5 gap-4'>
        <div className='card bg-blue-50 border-l-4 border-blue-500'>
          <div className='text-sm text-blue-700 font-medium'>Total Baskets</div>
          <div className='text-3xl font-bold text-blue-900 mt-1'>{basketSummary.total_baskets}</div>
          <div className='text-xs text-blue-600'>Analyzed</div>
        </div>
        <div className='card bg-green-50 border-l-4 border-green-500'>
          <div className='text-sm text-green-700 font-medium'>Unique Items</div>
          <div className='text-3xl font-bold text-green-900 mt-1'>{basketSummary.unique_items}</div>
          <div className='text-xs text-green-600'>Products</div>
        </div>
        <div className='card bg-purple-50 border-l-4 border-purple-500'>
          <div className='text-sm text-purple-700 font-medium'>Itemsets</div>
          <div className='text-2xl font-bold text-purple-900 mt-1'>{basketSummary.frequent_itemsets.toLocaleString()}</div>
          <div className='text-xs text-purple-600'>Patterns found</div>
        </div>
        <div className='card bg-orange-50 border-l-4 border-orange-500'>
          <div className='text-sm text-orange-700 font-medium'>Rules</div>
          <div className='text-2xl font-bold text-orange-900 mt-1'>{basketSummary.association_rules.toLocaleString()}</div>
          <div className='text-xs text-orange-600'>Associations</div>
        </div>
        <div className='card bg-pink-50 border-l-4 border-pink-500'>
          <div className='text-sm text-pink-700 font-medium'>Bundles</div>
          <div className='text-3xl font-bold text-pink-900 mt-1'>{basketSummary.bundling_opportunities}</div>
          <div className='text-xs text-pink-600'>Opportunities</div>
        </div>
      </div>

      {/* Explanation */}
      <div className='card bg-blue-50 border-l-4 border-blue-500'>
        <div className='flex items-start gap-3'>
          <div className='text-2xl'>💡</div>
          <div>
            <div className='font-bold text-blue-900 mb-2'>Understanding Association Metrics:</div>
            <div className='text-sm text-blue-800 space-y-1'>
              <div>• <strong>Support</strong>: How often products appear together (frequency)</div>
              <div>• <strong>Confidence</strong>: When A is bought, probability B is also bought</div>
              <div>• <strong>Lift</strong>: How much more likely B is bought when A is purchased (vs. randomly)</div>
              <div className='text-xs text-blue-600 mt-2'>Lift {'>'} 1 indicates positive correlation</div>
            </div>
          </div>
        </div>
      </div>

      {/* Top Association Rules */}
      <div className='card'>
        <h3 className='text-lg font-bold text-gray-900 mb-4 flex items-center gap-2'>
          <span>🔗</span>
          <span>Top Product Associations</span>
          <span className='text-sm font-normal text-gray-500'>(If-Then Rules)</span>
        </h3>

        <div className='space-y-4'>
          {topRules.map((rule, idx) => (
            <div key={idx} className='p-5 bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl border-l-4 border-blue-500'>
              {/* Rule Visual */}
              <div className='flex items-center gap-4 flex-wrap mb-3'>
                <div className='flex gap-2'>
                  <span className='text-sm text-gray-600 font-medium'>IF customer buys:</span>
                  {rule.antecedent.map(item => (
                    <span key={item} className='px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm font-semibold shadow'>
                      {item}
                    </span>
                  ))}
                </div>
                <span className='text-3xl'>→</span>
                <div className='flex gap-2'>
                  <span className='text-sm text-gray-600 font-medium'>THEN also buys:</span>
                  {rule.consequent.map(item => (
                    <span key={item} className='px-3 py-1.5 bg-purple-600 text-white rounded-lg text-sm font-semibold shadow'>
                      {item}
                    </span>
                  ))}
                </div>
              </div>

              {/* Metrics */}
              <div className='grid grid-cols-3 gap-4 mb-2'>
                <div className='text-sm'>
                  <span className='text-gray-600'>Support:</span>
                  <span className='ml-2 font-bold text-blue-700'>{rule.support}%</span>
                  <div className='text-xs text-gray-500'>Frequency in baskets</div>
                </div>
                <div className='text-sm'>
                  <span className='text-gray-600'>Confidence:</span>
                  <span className='ml-2 font-bold text-green-700'>{rule.confidence}%</span>
                  <div className='text-xs text-gray-500'>Probability</div>
                </div>
                <div className='text-sm'>
                  <span className='text-gray-600'>Lift:</span>
                  <span className='ml-2 font-bold text-purple-700'>{rule.lift}x</span>
                  <div className='text-xs text-gray-500'>Association strength</div>
                </div>
              </div>

              {/* Description */}
              <div className='text-sm text-gray-700 italic bg-white/50 p-2 rounded'>
                💡 {rule.description}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Bundling Opportunities */}
      <div className='card bg-gradient-to-r from-green-50 to-emerald-50 border-l-4 border-green-500'>
        <h3 className='text-lg font-bold text-green-900 mb-3 flex items-center gap-2'>
          <span>📦</span>
          <span>Recommended Product Bundles</span>
        </h3>
        <div className='grid grid-cols-1 md:grid-cols-2 gap-4'>
          <div className='p-4 bg-white rounded-lg shadow-sm'>
            <div className='font-bold text-gray-900 mb-2'>☕ Breakfast Bundle</div>
            <div className='text-sm text-gray-600'>Milk + Bread + Eggs</div>
            <div className='mt-2 text-xs text-green-700 font-semibold'>Lift: 2.17x | Expected increase: 117%</div>
          </div>
          <div className='p-4 bg-white rounded-lg shadow-sm'>
            <div className='font-bold text-gray-900 mb-2'>🎉 Snack Party Bundle</div>
            <div className='text-sm text-gray-600'>Chips + Soda + Dip</div>
            <div className='mt-2 text-xs text-green-700 font-semibold'>Lift: 1.95x | Expected increase: 95%</div>
          </div>
        </div>
      </div>
    </div>
  );
}