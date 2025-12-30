'use client';

const basketSummary = {
  total_baskets: 403,
  unique_items: 102,
  frequent_itemsets: 176924,
  association_rules: 106876,
  bundling_opportunities: 7
};

const topRules = [
  { antecedent: ['SKU0042'], consequent: ['SKU0069', 'SKU0081'], support: 0.308, confidence: 0.667, lift: 2.17, rule_strength: 1.44 },
  { antecedent: ['SKU0069', 'SKU0081'], consequent: ['SKU0042'], support: 0.308, confidence: 1.0, lift: 2.17, rule_strength: 2.17 },
  { antecedent: ['SKU0042'], consequent: ['SKU0092', 'SKU0073'], support: 0.385, confidence: 0.833, lift: 2.17, rule_strength: 1.81 },
];

export default function MarketBasketPage() {
  return (
    <div className='space-y-6'>
      <div>
        <h1 className='text-3xl font-bold text-gray-900'>Market Basket Analysis</h1>
        <p className='text-gray-500 mt-1'>Product affinity and bundling opportunities</p>
      </div>

      <div className='grid grid-cols-1 md:grid-cols-5 gap-4'>
        <div className='card bg-blue-50'><div className='text-sm text-blue-700'>Total Baskets</div><div className='text-3xl font-bold text-blue-900'>{basketSummary.total_baskets}</div></div>
        <div className='card bg-green-50'><div className='text-sm text-green-700'>Unique Items</div><div className='text-3xl font-bold text-green-900'>{basketSummary.unique_items}</div></div>
        <div className='card bg-purple-50'><div className='text-sm text-purple-700'>Itemsets</div><div className='text-3xl font-bold text-purple-900'>{basketSummary.frequent_itemsets.toLocaleString()}</div></div>
        <div className='card bg-orange-50'><div className='text-sm text-orange-700'>Rules</div><div className='text-3xl font-bold text-orange-900'>{basketSummary.association_rules.toLocaleString()}</div></div>
        <div className='card bg-pink-50'><div className='text-sm text-pink-700'>Bundles</div><div className='text-3xl font-bold text-pink-900'>{basketSummary.bundling_opportunities}</div></div>
      </div>

      <div className='card'>
        <h3 className='section-title'> Top Association Rules</h3>
        <div className='space-y-4'>
          {topRules.map((rule, idx) => (
            <div key={idx} className='p-4 bg-blue-50 rounded-lg'>
              <div className='flex items-center gap-3'>
                <div className='flex gap-2'>
                  {rule.antecedent.map(item => <span key={item} className='px-3 py-1 bg-blue-600 text-white rounded-full text-sm'>{item}</span>)}
                </div>
                <span className='text-2xl'></span>
                <div className='flex gap-2'>
                  {rule.consequent.map(item => <span key={item} className='px-3 py-1 bg-purple-600 text-white rounded-full text-sm'>{item}</span>)}
                </div>
              </div>
              <div className='mt-3 grid grid-cols-4 gap-4 text-sm'>
                <div><span className='text-gray-500'>Support:</span> <span className='ml-2 font-semibold'>{(rule.support * 100).toFixed(1)}%</span></div>
                <div><span className='text-gray-500'>Confidence:</span> <span className='ml-2 font-semibold'>{(rule.confidence * 100).toFixed(1)}%</span></div>
                <div><span className='text-gray-500'>Lift:</span> <span className='ml-2 font-semibold text-green-600'>{rule.lift.toFixed(2)}x</span></div>
                <div><span className='text-gray-500'>Strength:</span> <span className='ml-2 font-semibold text-blue-600'>{rule.rule_strength.toFixed(2)}</span></div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}