import { useState, useEffect } from 'react';
import { Package, TrendingUp, Layers, RefreshCw, ShoppingCart, ArrowRight, Info } from 'lucide-react';
import { Badge } from '@/app/components/ui/badge';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/app/components/ui/tooltip';

// Market basket data structure for tabular display
interface BasketRule {
  id: number;
  antecedent: string[];
  consequent: string[];
  support: number;
  confidence: number;
  lift: number;
  count: number;
}

// Sample cross-sell data (would come from market_basket_analysis.json in production)
const crossSellRules: BasketRule[] = [
  { id: 1, antecedent: ['Beer'], consequent: ['Diapers'], support: 0.12, confidence: 0.65, lift: 2.5, count: 1250 },
  { id: 2, antecedent: ['Bread', 'Butter'], consequent: ['Milk'], support: 0.18, confidence: 0.72, lift: 2.1, count: 1890 },
  { id: 3, antecedent: ['Chips'], consequent: ['Soda'], support: 0.15, confidence: 0.58, lift: 1.9, count: 1560 },
  { id: 4, antecedent: ['Beer'], consequent: ['Peanuts'], support: 0.10, confidence: 0.55, lift: 2.3, count: 1050 },
  { id: 5, antecedent: ['Coffee'], consequent: ['Sugar', 'Creamer'], support: 0.08, confidence: 0.62, lift: 2.8, count: 840 },
  { id: 6, antecedent: ['Pasta'], consequent: ['Tomato Sauce'], support: 0.14, confidence: 0.68, lift: 2.2, count: 1470 },
  { id: 7, antecedent: ['Wine'], consequent: ['Cheese'], support: 0.06, confidence: 0.48, lift: 3.1, count: 630 },
  { id: 8, antecedent: ['Rice'], consequent: ['Curry Paste'], support: 0.07, confidence: 0.42, lift: 2.6, count: 735 },
];

const bundles = [
  {
    name: 'Weekend Essentials',
    products: ['Beer', 'Chips', 'Diapers'],
    lift: 2.5,
    revenue: 5200,
  },
  {
    name: 'Party Pack',
    products: ['Beer', 'Peanuts', 'Soda'],
    lift: 2.1,
    revenue: 4800,
  },
  {
    name: 'Snack Bundle',
    products: ['Chips', 'Peanuts', 'Soda'],
    lift: 1.8,
    revenue: 3500,
  },
];

export function MerchandisingLab() {
  const [loading, setLoading] = useState(false);
  const [sortBy, setSortBy] = useState<'lift' | 'confidence' | 'support'>('lift');
  const [selectedRule, setSelectedRule] = useState<BasketRule | null>(null);

  // Sort rules based on selected criteria
  const sortedRules = [...crossSellRules].sort((a, b) => b[sortBy] - a[sortBy]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Merchandising Lab</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">Market Basket Analysis - Cross-Sell Recommendations</p>
        </div>
        <button className="px-6 py-3 bg-[#4318FF] text-white rounded-lg hover:bg-[#3311DD] font-semibold">
          Generate New Bundles
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="text-sm text-gray-600 dark:text-gray-400">Total Rules</div>
          <div className="text-2xl font-bold text-gray-900 dark:text-white">{crossSellRules.length}</div>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="flex items-center gap-2 mb-1">
            <div className="text-sm text-gray-600 dark:text-gray-400">Avg. Lift</div>
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger>
                  <Info size={14} className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300" />
                </TooltipTrigger>
                <TooltipContent>
                  <p>How much more likely items are bought together vs randomly.</p>
                  <p>Lift &gt; 1.0 means positive correlation.</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </div>
          <div className="text-2xl font-bold text-[#4318FF] dark:text-[#6a4aff]">
            {(crossSellRules.reduce((s, r) => s + r.lift, 0) / crossSellRules.length).toFixed(2)}x
          </div>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="flex items-center gap-2 mb-1">
            <div className="text-sm text-gray-600 dark:text-gray-400">Avg. Confidence</div>
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger>
                  <Info size={14} className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300" />
                </TooltipTrigger>
                <TooltipContent>
                  <p>Probability that the consequent is bought given the antecedent.</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </div>
          <div className="text-2xl font-bold text-green-600">
            {(crossSellRules.reduce((s, r) => s + r.confidence, 0) / crossSellRules.length * 100).toFixed(0)}%
          </div>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="text-sm text-gray-600 dark:text-gray-400">Total Transactions</div>
          <div className="text-2xl font-bold text-gray-900 dark:text-white">
            {crossSellRules.reduce((s, r) => s + r.count, 0).toLocaleString()}
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Association Rules Table */}
        <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white">Association Rules</h2>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600 dark:text-gray-400">Sort by:</span>
              <select
                className="px-3 py-1.5 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#4318FF]"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as 'lift' | 'confidence' | 'support')}
              >
                <option value="lift">Lift (Highest)</option>
                <option value="confidence">Confidence</option>
                <option value="support">Support</option>
              </select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 dark:bg-gray-700">
                <tr>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700 dark:text-gray-200">If Customer Buys</th>
                  <th className="px-4 py-3 text-center font-semibold text-gray-700 dark:text-gray-200"></th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700 dark:text-gray-200">Recommend</th>
                  <th className="px-4 py-3 text-right font-semibold text-gray-700 dark:text-gray-200">
                    <div className="flex items-center justify-end gap-1">
                      Lift
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger>
                            <Info size={14} className="text-gray-400" />
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Strength of association</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                    </div>
                  </th>
                  <th className="px-4 py-3 text-right font-semibold text-gray-700 dark:text-gray-200">
                    <div className="flex items-center justify-end gap-1">
                      Confidence
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger>
                            <Info size={14} className="text-gray-400" />
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Reliability of rule</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                    </div>
                  </th>
                  <th className="px-4 py-3 text-right font-semibold text-gray-700 dark:text-gray-200">
                    <div className="flex items-center justify-end gap-1">
                      Support
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger>
                            <Info size={14} className="text-gray-400" />
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Frequency in database</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                    </div>
                  </th>
                </tr>
              </thead>
              <tbody>
                {sortedRules.map((rule) => (
                  <tr
                    key={rule.id}
                    className={`border-t dark:border-gray-700 hover:bg-blue-50/50 dark:hover:bg-blue-900/10 cursor-pointer transition-colors ${selectedRule?.id === rule.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''
                      }`}
                    onClick={() => setSelectedRule(rule)}
                  >
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {rule.antecedent.map((item, i) => (
                          <Badge key={i} variant="outline" className="bg-gray-100 dark:bg-gray-700 dark:text-gray-200 dark:border-gray-600">
                            {item}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <ArrowRight className="text-gray-400" size={16} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {rule.consequent.map((item, i) => (
                          <Badge key={i} className="bg-[#4318FF]/10 text-[#4318FF] dark:bg-[#4318FF]/20 dark:text-[#6a4aff]">
                            {item}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span className={`font-semibold ${rule.lift > 2 ? 'text-green-600' : 'text-gray-900 dark:text-gray-200'}`}>
                        {rule.lift.toFixed(2)}x
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span className="font-medium dark:text-gray-200">{(rule.confidence * 100).toFixed(0)}%</span>
                    </td>
                    <td className="px-4 py-3 text-right text-gray-600 dark:text-gray-400">
                      {(rule.support * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg text-xs text-gray-600 dark:text-gray-400">
            <strong>Metrics Explained:</strong>
            <span className="ml-2">Lift = likelihood multiplier</span>
            <span className="ml-4">Confidence = probability of buying together</span>
            <span className="ml-4">Support = % of all transactions</span>
          </div>
        </div>

        {/* Sidebar: Bundle Builder + Insights */}
        <div className="space-y-6">
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
            <h2 className="text-lg font-bold text-gray-900 dark:text-white mb-4">Top Suggested Bundles</h2>
            <div className="space-y-4">
              {bundles.map((bundle, index) => (
                <div
                  key={index}
                  className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg hover:bg-blue-50 dark:hover:bg-blue-900/10 transition-colors cursor-pointer"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="font-semibold text-gray-900 dark:text-white">{bundle.name}</div>
                    <Package className="text-[#4318FF] dark:text-[#6a4aff]" size={18} />
                  </div>
                  <div className="flex flex-wrap gap-1 mb-3">
                    {bundle.products.map((product, i) => (
                      <span
                        key={i}
                        className="px-2 py-1 bg-white dark:bg-gray-600 rounded text-xs text-gray-700 dark:text-gray-200 shadow-sm"
                      >
                        {product}
                      </span>
                    ))}
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <div className="text-gray-600 dark:text-gray-400">Lift Score</div>
                      <div className="font-bold text-[#4318FF] dark:text-[#6a4aff]">{bundle.lift}x</div>
                    </div>
                    <div>
                      <div className="text-gray-600 dark:text-gray-400">Impact</div>
                      <div className="font-bold text-green-600">+${bundle.revenue}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
            <h2 className="text-lg font-bold text-gray-900 dark:text-white mb-4">Insights</h2>
            <div className="space-y-3 text-sm">
              <div className="flex items-start gap-3">
                <TrendingUp className="text-green-600 mt-0.5" size={16} />
                <div>
                  <div className="font-semibold text-gray-900 dark:text-white">Strong Correlation</div>
                  <div className="text-gray-600 dark:text-gray-400 text-xs">Beer & Diapers show 65% co-purchase rate</div>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Layers className="text-blue-600 mt-0.5" size={16} />
                <div>
                  <div className="font-semibold text-gray-900 dark:text-white">Cross-Category</div>
                  <div className="text-gray-600 dark:text-gray-400 text-xs">Snacks + Beverages drive 40% of bundles</div>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <ShoppingCart className="text-purple-600 mt-0.5" size={16} />
                <div>
                  <div className="font-semibold text-gray-900 dark:text-white">Bundle Opportunity</div>
                  <div className="text-gray-600 dark:text-gray-400 text-xs">Wine + Cheese has highest lift at 3.1x</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Shelf Layout Simulator - Kept from original */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
        <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-6">Shelf Layout Optimizer</h2>
        <div className="grid grid-cols-8 gap-2 mb-6">
          {['Beer', 'Wine', 'Soda', 'Water', 'Chips', 'Diapers', 'Peanuts', 'Candy'].map((product, index) => (
            <div
              key={index}
              className={`p-4 rounded-lg text-center text-sm font-semibold ${product === 'Beer' || product === 'Diapers' || product === 'Peanuts'
                ? 'bg-[#4318FF] text-white'
                : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-white'
                }`}
            >
              {product}
            </div>
          ))}
        </div>
        <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
          <div className="font-semibold text-gray-900 dark:text-white mb-2">💡 Recommendation</div>
          <div className="text-sm text-gray-700 dark:text-gray-300">
            Move <span className="font-semibold">Peanuts</span> next to <span className="font-semibold">Beer</span> to increase conversion by an estimated <span className="font-semibold text-green-600">+12%</span>
          </div>
        </div>
      </div>

      {/* Data Source Footer */}
      <div className="flex items-center justify-between text-xs text-gray-400 pt-4 border-t dark:border-gray-700">
        <div>Data Source: Tabular Market Basket Analysis (replaced graph database)</div>
        <div>{crossSellRules.length} association rules • {bundles.length} suggested bundles</div>
      </div>
    </div>
  );
}
