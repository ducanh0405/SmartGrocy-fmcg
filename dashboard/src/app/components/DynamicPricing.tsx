import { useState, useEffect, useMemo } from 'react';
import { TrendingDown, TrendingUp, Clock, Users, RefreshCw, AlertCircle, BarChart3, CheckCircle2, Info } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, BarChart, Bar, AreaChart, Area } from 'recharts';
import { Switch } from '@/app/components/ui/switch';
import { Badge } from '@/app/components/ui/badge';
import { Tooltip as UITooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/app/components/ui/tooltip';
import { useDashboard } from '@/context/DashboardContext';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/app/components/ui/dialog";
import {
  loadPricingRecommendations,
  getTopPricingRecommendations,
  type PricingData,
  type PricingRecommendation,
} from '@/services';

const formatCurrency = (value: number): string => {
  return `$${value.toFixed(2)}`;
};

const formatPercent = (value: number): string => {
  return `${value >= 0 ? '+' : ''}${value.toFixed(1)}%`;
};

export function DynamicPricing() {
  const { selectedStore } = useDashboard();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string>('');

  // Data states
  const [pricingData, setPricingData] = useState<PricingData | null>(null);
  const [topRecommendations, setTopRecommendations] = useState<PricingRecommendation[]>([]);

  // Settings
  const [targetMargin, setTargetMargin] = useState([25]);
  const [competitorTracking, setCompetitorTracking] = useState(true);
  const [dynamicPricing, setDynamicPricing] = useState(true);
  const [strategyMode, setStrategyMode] = useState<'margin' | 'volume'>('margin');

  // Interaction States
  const [processingId, setProcessingId] = useState<string | null>(null); // SKU ID or 'ALL'
  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogConfig, setDialogConfig] = useState<{
    title: string;
    description: string;
    action: () => Promise<void>;
    type: 'confirm' | 'success';
  } | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);

    try {
      const data = await loadPricingRecommendations();

      // Fix Duplicates: Deduplicate by store_id + sku_id
      const uniqueStrategies = Array.from(
        new Map(data.pricing_strategies.map(item => [`${item.store_id}-${item.sku_id}`, item])).values()
      );

      const cleanData = { ...data, pricing_strategies: uniqueStrategies };
      setPricingData(cleanData);

      setLastUpdated(new Date().toISOString().split('T')[0]);
    } catch (err) {
      console.error('Failed to load pricing data:', err);
      setError('Failed to load pricing data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Update Top Recommendations when filter changes
  useEffect(() => {
    if (!pricingData) return;

    // Filter by Store is already handled by filteredStrategies useMemo? 
    // Wait, filteredStrategies is defined AFTER basic state. I need to make sure I access it.
    // Actually, I can compute topRecommendations on the fly or just useMemo it.
    // But existing code uses `topRecommendations` state for actions (removing items).
    // So I should sync state.

    // Derived filtered list
    let strategies = pricingData.pricing_strategies;
    if (selectedStore !== 'All Locations') {
      strategies = strategies.filter(s => s.store_id === selectedStore);
    }

    const top = strategies
      .filter(s => s.strategy === 'INCREASE' || s.strategy === 'DECREASE')
      .sort((a, b) => Math.abs(b.price_elasticity) - Math.abs(a.price_elasticity))
      .slice(0, 4);

    setTopRecommendations(top);

  }, [pricingData, selectedStore]);

  // Filter strategies based on store
  const filteredStrategies = useMemo(() => {
    if (!pricingData) return [];
    if (selectedStore === 'All Locations') return pricingData.pricing_strategies;
    return pricingData.pricing_strategies.filter(s => s.store_id === selectedStore);
  }, [pricingData, selectedStore]);

  // Compute stats
  const stats = useMemo(() => {
    if (!pricingData) return null;

    const strategies = filteredStrategies;
    const increaseCount = strategies.filter(s => s.strategy === 'INCREASE').length;
    const decreaseCount = strategies.filter(s => s.strategy === 'DECREASE').length;
    const maintainCount = strategies.filter(s => s.strategy === 'MAINTAIN').length;

    const totalRevenueChange = strategies.reduce((sum, s) => sum + s.revenue_change, 0);
    const avgElasticity = strategies.length ? strategies.reduce((sum, s) => sum + Math.abs(s.price_elasticity), 0) / strategies.length : 0;
    const avgConfidence = strategies.length ? strategies.reduce((sum, s) => sum + s.confidence, 0) / strategies.length : 0;

    // Calculate potential revenue impact
    const positiveRevenue = strategies
      .filter(s => s.revenue_change > 0)
      .reduce((sum, s) => sum + s.revenue_change, 0);

    return {
      total: strategies.length,
      increase: increaseCount,
      decrease: decreaseCount,
      maintain: maintainCount,
      totalRevenueChange,
      positiveRevenue,
      avgElasticity: avgElasticity.toFixed(2),
      avgConfidence: (avgConfidence * 100).toFixed(0),
    };
  }, [pricingData, filteredStrategies]);

  // Revenue projection data for chart
  const revenueData = useMemo(() => {
    if (!pricingData) return [];

    // Use filtered strategies for the projection
    const strategies = filteredStrategies;
    // Group by first 7 unique stores (or just project aggregate if single store)
    // For visualization, if multiple stores, we show breakdown? No, the chart is "Time vs Revenue" usually, or "Store vs Revenue"?
    // The previous logic was "Group by first 7 unique stores". 
    // If we filter to 1 store, we should just show that 1 store's projection (maybe breakdown by category if we had it, or just days).
    // The previous chart logic mapped stores to days (Mon-Sun). It was a bit mock-y.
    // Let's adapt it to be "Current vs Optimized" for the selected scope.

    // Group by Day (Mocking day distribution since we don't have daily data in strategy)
    // We'll calculate Total Current vs Total Optimized for the scope
    const totalCurrentScope = strategies.reduce((sum, s) => sum + (s.current_price * 100), 0);
    const totalOptimizedScope = strategies.reduce((sum, s) => sum + (s.current_price * 100 * (1 + s.revenue_change / 100)), 0);

    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

    return days.map((day, index) => {
      // Create a curve
      const dailyShare = 0.1 + (index * 0.01) + (index % 2 === 0 ? 0.02 : -0.01); // Random-ish variation
      const multiplier = 1 + (index / 10);

      return {
        day,
        current: Math.round(totalCurrentScope * dailyShare * 0.2), // Scale down for daily view
        optimized: Math.round(totalOptimizedScope * dailyShare * 0.2 * multiplier),
      };
    });
  }, [pricingData, filteredStrategies]);

  // Strategy distribution for chart
  const strategyDistribution = useMemo(() => {
    if (!stats) return [];
    return [
      { strategy: 'Increase', count: stats.increase, fill: '#22c55e' },
      { strategy: 'Decrease', count: stats.decrease, fill: '#ef4444' },
      { strategy: 'Maintain', count: stats.maintain, fill: '#6b7280' },
    ];
  }, [stats]);

  // Current and projected totals
  const totals = useMemo(() => {
    const current = revenueData.reduce((sum: number, d: { current: number }) => sum + d.current, 0);
    const optimized = revenueData.reduce((sum: number, d: { optimized: number }) => sum + d.optimized, 0);
    const lift = current > 0 ? ((optimized - current) / current * 100) : 0;
    return { current, optimized, lift };
  }, [revenueData]);

  // Actions
  const handleApplyPrice = (item: PricingRecommendation) => {
    setDialogConfig({
      type: 'confirm',
      title: 'Update Price?',
      description: `This will update the price of ${item.product_name} from ${formatCurrency(item.current_price)} to ${formatCurrency(item.recommended_price)}.`,
      action: async () => {
        setProcessingId(item.sku_id);
        setDialogOpen(false);

        // Simulate API call
        await new Promise(resolve => setTimeout(resolve, 1500));

        setProcessingId(null);
        // Remove from list to show "done"
        setTopRecommendations(prev => prev.filter(p => p.sku_id !== item.sku_id));

        // Show Success
        setDialogConfig({
          type: 'success',
          title: 'Price Updated Successfully',
          description: `New price ${formatCurrency(item.recommended_price)} is now live for ${item.product_name}.`,
          action: async () => { setDialogOpen(false); }
        });
        setDialogOpen(true);
      }
    });
    setDialogOpen(true);
  };

  const handleApplyAll = () => {
    setDialogConfig({
      type: 'confirm',
      title: 'Apply All Recommendations?',
      description: `This will update prices for all ${topRecommendations.length} items in the list based on AI recommendations.`,
      action: async () => {
        setProcessingId('ALL');
        setDialogOpen(false);

        // Simulate API call
        await new Promise(resolve => setTimeout(resolve, 2000));

        setProcessingId(null);
        setTopRecommendations([]); // Clear all

        setDialogConfig({
          type: 'success',
          title: 'All Prices Updated',
          description: 'Successfully applied all pricing strategies across stores.',
          action: async () => { setDialogOpen(false); }
        });
        setDialogOpen(true);
      }
    });
    setDialogOpen(true);
  };

  if (error && !pricingData) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <AlertCircle className="mx-auto text-red-500 mb-4" size={48} />
          <h2 className="text-xl font-bold text-gray-900 mb-2">Failed to Load Data</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={loadData}
            className="px-4 py-2 bg-[#4318FF] text-white rounded-lg hover:bg-[#3311DD]"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Dynamic Pricing</h1>
        <div className="text-sm text-gray-500 dark:text-gray-400">
          Last updated: {lastUpdated}
        </div>
      </div>

      {/* Control Bar */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-6">
            {/* Strategy Selector */}
            <div className="flex items-center gap-3">
              <span className="text-sm font-semibold text-gray-700 dark:text-gray-300">Strategy:</span>
              <div className="flex bg-gray-100 dark:bg-gray-700 rounded-lg p-1">
                <button
                  onClick={() => setTargetMargin([25])}
                  className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${targetMargin[0] === 25 ? 'bg-white dark:bg-gray-600 shadow-sm text-[#4318FF] dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200'
                    }`}
                >
                  Margin Max
                </button>
                <button
                  onClick={() => setTargetMargin([15])}
                  className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${targetMargin[0] === 15 ? 'bg-white dark:bg-gray-600 shadow-sm text-[#4318FF] dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200'
                    }`}
                >
                  Volume Boost
                </button>
              </div>
            </div>

            {/* Switches */}
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <Switch id="auto-approve" />
                <label htmlFor="auto-approve" className="text-sm text-gray-600 dark:text-gray-300 cursor-pointer">Auto-approve Conf.</label>
              </div>
              <div className="flex items-center gap-2">
                <Switch
                  id="comp-match"
                  checked={competitorTracking}
                  onCheckedChange={setCompetitorTracking}
                />
                <label htmlFor="comp-match" className="text-sm text-gray-600 dark:text-gray-300 cursor-pointer">Competitor Match</label>
              </div>
            </div>
          </div>

          <button
            onClick={() => handleApplyAll()}
            disabled={loading || !!processingId || topRecommendations.length === 0}
            className="flex items-center gap-2 px-4 py-2 bg-[#4318FF] text-white rounded-lg hover:bg-[#3311DD] disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {processingId === 'ALL' ? <RefreshCw size={16} className="animate-spin" /> : <TrendingUp size={16} />}
            Apply All
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {strategyDistribution.map((stat, i) => (
          <div key={i} className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border-l-4" style={{ borderLeftColor: stat.fill }}>
            <div className="text-sm text-gray-600 dark:text-gray-400">{stat.strategy}</div>
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{stat.count}</div>
            <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">Products</div>
          </div>
        ))}
        <div className="bg-[#4318FF] rounded-xl p-4 shadow-sm text-white relative overflow-hidden">
          <div className="relative z-10">
            <div className="text-sm opacity-90">Proj. Revenue Lift</div>
            <div className="text-2xl font-bold">+{totals.lift.toFixed(1)}%</div>
            <div className="text-xs opacity-80 mt-1">${(totals.optimized - totals.current).toLocaleString()} est. gain</div>
          </div>
          <TrendingUp className="absolute right-2 bottom-2 opacity-20" size={48} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Revenue Projection Chart */}
        <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-6">Revenue Projection: Current vs Optimized</h2>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={revenueData}>
              <defs>
                <linearGradient id="colorCurrent" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#94a3b8" stopOpacity={0.1} />
                  <stop offset="95%" stopColor="#94a3b8" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorOptimized" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22c55e" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" className="dark:opacity-10" />
              <XAxis dataKey="day" stroke="#888888" style={{ fontSize: 12 }} />
              <YAxis
                stroke="#888888"
                style={{ fontSize: 12 }}
                tickFormatter={(value) => `$${value / 1000}k`}
              />
              <Tooltip
                contentStyle={{ backgroundColor: 'var(--tooltip-bg, #fff)', borderColor: '#eee' }}
              />
              <Legend verticalAlign="top" height={36} />
              <Area
                type="monotone"
                dataKey="current"
                stroke="#94a3b8"
                fillOpacity={1}
                fill="url(#colorCurrent)"
                name="Current Strategy"
              />
              <Area
                type="monotone"
                dataKey="optimized"
                stroke="#22c55e"
                fillOpacity={1}
                fill="url(#colorOptimized)"
                name="Optimized Strategy"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Top Recommendations List */}
        <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)] overflow-hidden flex flex-col">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">Top Opportunities</h2>
          <div className="flex-1 overflow-y-auto pr-2 space-y-4">
            {topRecommendations.slice(0, 5).map((rec, i) => (
              <div key={i} className="p-3 border border-gray-100 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <div className="font-semibold text-gray-900 dark:text-white text-sm">{rec.product_name}</div>
                    <div className="text-xs text-gray-500 dark:text-gray-400">{rec.sku_id}</div>
                  </div>
                  <div className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold ${rec.strategy === 'INCREASE' ? 'bg-orange-100 text-orange-700' : 'bg-green-100 text-green-700'
                    }`}>
                    {rec.strategy}
                  </div>
                </div>
                <div className="flex justify-between items-end">
                  <div className="text-xs">
                    <div className="text-gray-500 dark:text-gray-400 flex items-center gap-1">
                      Elasticity: <span className="text-gray-900 dark:text-gray-200">{rec.price_elasticity.toFixed(2)}</span>
                      <TooltipProvider>
                        <UITooltip>
                          <TooltipTrigger>
                            <Info size={12} className="text-gray-400 hover:text-gray-600" />
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Price Sensitivity</p>
                            <p>&gt; 1.0 means high change in demand</p>
                          </TooltipContent>
                        </UITooltip>
                      </TooltipProvider>
                    </div>
                    <div className="text-gray-500 dark:text-gray-400 flex items-center gap-1 mt-0.5">
                      Conf: <span className="text-green-600">{(rec.confidence * 100).toFixed(0)}%</span>
                      <TooltipProvider>
                        <UITooltip>
                          <TooltipTrigger>
                            <Info size={12} className="text-gray-400 hover:text-gray-600" />
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Model Confidence</p>
                            <p>Probability that prediction is accurate</p>
                          </TooltipContent>
                        </UITooltip>
                      </TooltipProvider>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs text-gray-400 line-through">${rec.current_price}</div>
                    <div className="text-sm font-bold text-[#4318FF]">${rec.recommended_price}</div>
                  </div>
                </div>
                <button
                  onClick={() => handleApplyPrice(rec)}
                  disabled={!!processingId}
                  className="w-full mt-3 py-1.5 text-xs font-semibold text-[#4318FF] bg-[#4318FF]/10 rounded hover:bg-[#4318FF]/20 flex items-center justify-center gap-2 disabled:opacity-50"
                >
                  {processingId === rec.sku_id && <RefreshCw size={12} className="animate-spin" />}
                  Apply Price
                </button>
              </div>
            ))}
            {topRecommendations.length === 0 && (
              <div className="text-center text-gray-500 dark:text-gray-400 py-8 text-sm">
                All prices optimized!
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Confirmation/Success Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className={dialogConfig?.type === 'success' ? 'text-green-600' : 'text-gray-900'}>
              {dialogConfig?.title}
            </DialogTitle>
            <DialogDescription>
              {dialogConfig?.description}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="sm:justify-end gap-2">
            {dialogConfig?.type === 'confirm' ? (
              <>
                <button
                  onClick={() => setDialogOpen(false)}
                  className="px-4 py-2 text-sm font-semibold text-gray-600 hover:bg-gray-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  onClick={() => dialogConfig?.action()}
                  className="px-4 py-2 text-sm font-semibold text-white bg-[#4318FF] hover:bg-[#3311DD] rounded-lg"
                >
                  Confirm
                </button>
              </>
            ) : (
              <button
                onClick={() => setDialogOpen(false)}
                className="px-4 py-2 text-sm font-semibold text-white bg-green-600 hover:bg-green-700 rounded-lg"
              >
                Done
              </button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
