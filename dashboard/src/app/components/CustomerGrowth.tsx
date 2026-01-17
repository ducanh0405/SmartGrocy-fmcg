import { useState, useEffect, useMemo } from 'react';
import { TrendingUp, DollarSign, ShoppingBag, AlertCircle, CheckCircle2, Send, Mail, Info } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ScatterChart, Scatter, Cell } from 'recharts';
import { Progress } from '@/app/components/ui/progress';
import { Tooltip as UITooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/app/components/ui/tooltip';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/app/components/ui/dialog";
import { useDashboard } from '@/context/DashboardContext';

// Mock data generator for different stores
const getChannelData = (storeId: string) => {
  const multiplier = storeId === 'All Locations' ? 1 : (parseInt(storeId.replace(/\D/g, '')) || 1) * 0.5 + 0.5;
  return [
    { channel: 'Online', revenue: Math.round(125000 * multiplier) },
    { channel: 'In-Store', revenue: Math.round(185000 * multiplier * 1.2) }, // Stores have more in-store typically
  ];
};

const getRFMData = (storeId: string) => {
  // Just shuffle or shift data slightly based on store
  const seed = storeId === 'All Locations' ? 0 : parseInt(storeId.replace(/\D/g, '')) || 0;
  return [
    { recency: 10 + seed, frequency: 45 - seed, monetary: 5000 + seed * 100, segment: 'Champions' },
    { recency: 15 + seed, frequency: 38 - seed, monetary: 4200, segment: 'Champions' },
    { recency: 25, frequency: 32 + seed, monetary: 3800, segment: 'Loyal' },
    { recency: 40 + seed, frequency: 28, monetary: 2900, segment: 'Loyal' },
    { recency: 60, frequency: 20 + seed, monetary: 1800, segment: 'At Risk' },
    { recency: 75 + seed, frequency: 15, monetary: 1200, segment: 'At Risk' },
    { recency: 90, frequency: 8 + seed, monetary: 600, segment: 'Lost' },
    { recency: 100 + seed, frequency: 5, monetary: 400, segment: 'Lost' },
    { recency: 5, frequency: 42 + seed, monetary: 4800, segment: 'Champions' },
    { recency: 30 + seed, frequency: 35, monetary: 3500, segment: 'Loyal' },
    { recency: 55, frequency: 22 + seed, monetary: 2100, segment: 'At Risk' },
    { recency: 85 + seed, frequency: 12, monetary: 800, segment: 'Lost' },
  ];
};

const getChurnAlerts = (storeId: string) => {
  // Return subset or different alerts
  if (storeId === 'All Locations') return [
    { id: 'C-1024', segment: 'Champions', churnProb: 72, product: 'Premium Membership', lastPurchase: '45 days ago', email: 'sarah.k@example.com' },
    { id: 'C-2155', segment: 'Loyal', churnProb: 65, product: 'Weekly Groceries Bundle', lastPurchase: '38 days ago', email: 'mike.j@example.com' },
    { id: 'C-3891', segment: 'At Risk', churnProb: 88, product: 'Organic Produce Box', lastPurchase: '62 days ago', email: 'emma.w@example.com' },
    { id: 'C-4523', segment: 'Champions', churnProb: 58, product: 'Fresh Dairy Package', lastPurchase: '29 days ago', email: 'david.b@example.com' },
  ];

  // Different mock set for specific stores (simulated)
  const seed = parseInt(storeId.replace(/\D/g, '')) || 1;
  return [
    { id: `C-${1000 + seed}`, segment: 'Champions', churnProb: 70 + seed, product: 'Premium Membership', lastPurchase: '42 days ago', email: `user${seed}@example.com` },
    { id: `C-${2000 + seed}`, segment: 'Loyal', churnProb: 60 + seed, product: 'Weekly Bundle', lastPurchase: '35 days ago', email: `user${seed + 1}@example.com` },
  ];
};

const getMetrics = (storeId: string) => {
  const multiplier = storeId === 'All Locations' ? 1 : 0.8 + Math.random() * 0.4;
  return {
    cac: Math.round(42 * multiplier),
    ltv: Math.round(1247 * multiplier),
    ratio: (29.7 * multiplier).toFixed(1)
  }
}

const getSegmentColor = (segment: string) => {
  switch (segment) {
    case 'Champions':
      return '#FFD700';
    case 'Loyal':
      return '#4318FF';
    case 'At Risk':
      return '#FF4444';
    case 'Lost':
      return '#888888';
    default:
      return '#cccccc';
  }
};

export function CustomerGrowth() {
  const { selectedStore } = useDashboard();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string>('');
  const [dialogConfig, setDialogConfig] = useState<{
    type: 'confirm' | 'success';
    customer?: { id: string; email?: string; product: string };
  } | null>(null);

  // Derived state based on store selection
  const channelData = useMemo(() => getChannelData(selectedStore), [selectedStore]);
  const rfmData = useMemo(() => getRFMData(selectedStore), [selectedStore]);
  const churnAlerts = useMemo(() => getChurnAlerts(selectedStore), [selectedStore]);
  const metrics = useMemo(() => getMetrics(selectedStore), [selectedStore]);

  useEffect(() => {
    setLastUpdated(new Date().toISOString().split('T')[0]);
  }, []);

  const handleSendEmail = (customer: any) => {
    setDialogConfig({
      type: 'confirm',
      customer
    });
    setDialogOpen(true);
  };

  const confirmSend = async () => {
    if (!dialogConfig?.customer) return;

    setProcessing(true);
    await new Promise(resolve => setTimeout(resolve, 1500));
    setProcessing(false);

    setDialogConfig({
      type: 'success',
      customer: dialogConfig.customer
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Customer Growth Hub</h1>
        <div className="text-sm text-gray-500 dark:text-gray-400">
          Last updated: {lastUpdated}
        </div>
      </div>

      {/* Top Section: Channel Mix & KPIs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Channel Mix */}
        <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-6">Revenue by Channel</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={channelData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" className="dark:opacity-10" />
              <XAxis type="number" stroke="#888888" style={{ fontSize: 12 }} />
              <YAxis dataKey="channel" type="category" stroke="#888888" style={{ fontSize: 12 }} />
              <Tooltip
                contentStyle={{ backgroundColor: 'var(--tooltip-bg, #fff)', borderColor: '#eee', color: '#333' }}
              />
              <Bar dataKey="revenue" fill="#4318FF" radius={[0, 8, 8, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-4 mt-6 pt-6 border-t dark:border-gray-700">
            <div className="text-center">
              <div className="text-sm text-gray-600 dark:text-gray-400">Total Channel Mix</div>
              <div className="text-2xl font-bold text-gray-900 dark:text-white mt-1">$310K</div>
            </div>
            <div className="text-center">
              <div className="text-sm text-gray-600 dark:text-gray-400">Growth vs Last Month</div>
              <div className="text-2xl font-bold text-green-600 mt-1">+12.5%</div>
            </div>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="space-y-4">
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-orange-100 rounded-lg">
                <DollarSign className="text-orange-600" size={20} />
              </div>
              <div className="text-sm text-gray-600 dark:text-gray-400 flex items-center gap-1">
                CAC
                <TooltipProvider>
                  <UITooltip>
                    <TooltipTrigger>
                      <Info size={14} className="text-gray-400 hover:text-gray-600" />
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Customer Acquisition Cost</p>
                      <p>Marketing Spend / New Customers</p>
                    </TooltipContent>
                  </UITooltip>
                </TooltipProvider>
              </div>
            </div>
            <div className="text-2xl font-bold text-gray-900 dark:text-white">${metrics.cac}</div>
            <div className="text-xs text-green-600 mt-1">-8% vs target</div>
          </div>

          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-blue-100 rounded-lg">
                <TrendingUp className="text-blue-600" size={20} />
              </div>
              <div className="text-sm text-gray-600 dark:text-gray-400 flex items-center gap-1">
                LTV
                <TooltipProvider>
                  <UITooltip>
                    <TooltipTrigger>
                      <Info size={14} className="text-gray-400 hover:text-gray-600" />
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Customer Lifetime Value</p>
                      <p>Avg Order Value × Frequency × Lifespan</p>
                    </TooltipContent>
                  </UITooltip>
                </TooltipProvider>
              </div>
            </div>
            <div className="text-2xl font-bold text-gray-900 dark:text-white">${metrics.ltv}</div>
            <div className="text-xs text-green-600 mt-1">+15% vs avg</div>
          </div>

          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-purple-100 rounded-lg">
                <ShoppingBag className="text-purple-600" size={20} />
              </div>
              <div className="text-sm text-gray-600 dark:text-gray-400 flex items-center gap-1">
                LTV:CAC Ratio
                <TooltipProvider>
                  <UITooltip>
                    <TooltipTrigger>
                      <Info size={14} className="text-gray-400 hover:text-gray-600" />
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Metric of profitability</p>
                      <p>&gt; 3:1 is considered healthy</p>
                    </TooltipContent>
                  </UITooltip>
                </TooltipProvider>
              </div>
            </div>
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{metrics.ratio}x</div>
            <div className="text-xs text-green-600 mt-1">Excellent</div>
          </div>
        </div>
      </div>

      {/* RFM Matrix */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white">Customer Segmentation (RFM)</h2>
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: '#FFD700' }}></div>
              <span className="text-sm text-gray-600 dark:text-gray-300">Champions</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: '#4318FF' }}></div>
              <span className="text-sm text-gray-600 dark:text-gray-300">Loyal</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: '#FF4444' }}></div>
              <span className="text-sm text-gray-600 dark:text-gray-300">At Risk</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: '#888888' }}></div>
              <span className="text-sm text-gray-600 dark:text-gray-300">Lost</span>
            </div>
          </div>
        </div>

        <ResponsiveContainer width="100%" height={350}>
          <ScatterChart>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" className="dark:opacity-10" />
            <XAxis
              type="number"
              dataKey="recency"
              name="Recency (days)"
              stroke="#888888"
              style={{ fontSize: 12 }}
              label={{ value: 'Recency (days)', position: 'insideBottom', offset: -5 }}
            />
            <YAxis
              type="number"
              dataKey="frequency"
              name="Frequency"
              stroke="#888888"
              style={{ fontSize: 12 }}
              label={{ value: 'Frequency', angle: -90, position: 'insideLeft' }}
            />
            <Tooltip
              cursor={{ strokeDasharray: '3 3' }}
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const data = payload[0].payload;
                  return (
                    <div className="bg-white p-3 rounded-lg shadow-lg border text-sm text-gray-900">
                      <div className="font-semibold">{data.segment}</div>
                      <div className="text-xs text-gray-600 mt-1">
                        Recency: {data.recency} days
                      </div>
                      <div className="text-xs text-gray-600">
                        Frequency: {data.frequency} purchases
                      </div>
                      <div className="text-xs text-gray-600">
                        Value: ${data.monetary}
                      </div>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Scatter name="Customers" data={rfmData} fill="#8884d8">
              {rfmData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={getSegmentColor(entry.segment)} />
              ))}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>

      {/* Churn Alert Table */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
        <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">High Risk Customers</h2>
        <div className="space-y-3">
          {churnAlerts.map((customer) => (
            <div
              key={customer.id}
              className="flex items-center justify-between p-4 border border-gray-200 dark:border-gray-700 rounded-lg hover:border-[#4318FF] transition-colors"
            >
              <div className="flex items-center gap-4 flex-1">
                <div className="w-12 h-12 bg-gradient-to-br from-[#4318FF] to-[#6C3BFF] rounded-lg flex items-center justify-center text-white font-semibold">
                  {customer.id.split('-')[1]}
                </div>
                <div>
                  <div className="font-semibold text-gray-900 dark:text-white">{customer.id}</div>
                  <div className="text-sm text-gray-600 dark:text-gray-400">{customer.segment} • Last: {customer.lastPurchase}</div>
                </div>
              </div>

              <div className="flex items-center gap-6">
                <div className="w-32">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="text-gray-600 dark:text-gray-400">Churn Risk</span>
                    <span className="font-semibold text-red-600">{customer.churnProb}%</span>
                  </div>
                  <Progress value={customer.churnProb} className="h-2" />
                </div>

                <div className="text-sm text-gray-600 dark:text-gray-400 w-48">
                  Recommend: <span className="font-semibold text-[#4318FF] dark:text-[#6a4aff]">{customer.product}</span>
                </div>

                <button
                  onClick={() => handleSendEmail(customer)}
                  className="px-4 py-2 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded-lg text-sm hover:bg-gray-50 dark:hover:bg-gray-600 flex items-center gap-2"
                >
                  <Mail size={16} />
                  Send Retention Email
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Email Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{dialogConfig?.type === 'success' ? 'Email Sent!' : 'Send Retention Offer'}</DialogTitle>
            <DialogDescription>
              {dialogConfig?.type === 'success'
                ? `Retention offer successfully sent into queue for ${dialogConfig?.customer?.id}.`
                : `Send specialized retention offer for "${dialogConfig?.customer?.product}" to ${dialogConfig?.customer?.id}?`
              }
            </DialogDescription>
          </DialogHeader>

          <div className="py-2">
            {dialogConfig?.type === 'confirm' && (
              <div className="bg-gray-50 dark:bg-gray-900/50 p-3 rounded-lg text-sm text-gray-600 dark:text-gray-300 border border-gray-200 dark:border-gray-700">
                <p><strong>To:</strong> {dialogConfig.customer?.email}</p>
                <p><strong>Subject:</strong> Exclusive Offer: 20% off your next {dialogConfig.customer?.product}!</p>
              </div>
            )}
          </div>

          <DialogFooter className="sm:justify-end gap-2">
            {dialogConfig?.type === 'confirm' ? (
              <>
                <button
                  onClick={() => setDialogOpen(false)}
                  className="px-4 py-2 text-sm font-semibold text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmSend}
                  disabled={processing}
                  className="flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white bg-[#4318FF] hover:bg-[#3311DD] rounded-lg"
                >
                  {processing ? 'Sending...' : (
                    <>
                      <Send size={14} /> Send Email
                    </>
                  )}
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
