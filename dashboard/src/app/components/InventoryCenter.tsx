
import { useState, useEffect, useMemo } from 'react';
import { Filter, Download, Plus, ChevronRight, RefreshCw, AlertCircle, CheckCircle2 } from 'lucide-react';
import { Progress } from '@/app/components/ui/progress';
import { Badge } from '@/app/components/ui/badge';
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
  loadInventoryRecommendations,
  loadABCXYZMatrix,
  getInventoryWithABC,
  type InventoryData,
  type ABCXYZItem,
  type InventoryRecommendation,
} from '@/services';

type EnrichedInventory = InventoryRecommendation & {
  abc_class?: string;
  xyz_class?: string;
};

export function InventoryCenter() {
  const { selectedStore, searchQuery } = useDashboard();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRow, setSelectedRow] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string>('');

  // Data states
  const [inventory, setInventory] = useState<EnrichedInventory[]>([]);
  const [abcMatrix, setAbcMatrix] = useState<ABCXYZItem[]>([]);

  // Local Filters
  const [priorityFilter, setPriority] = useState<string>('All Priorities');
  const [abcFilter, setAbcFilter] = useState<string>('ABC: All Classes');

  // Advanced Filters State
  const [showFilters, setShowFilters] = useState(false);
  const [filters, setFilters] = useState({
    minStock: '',
    maxLeadTime: '',
    overstockOnly: false,
  });

  // Apply Advanced Filters
  const applyFilters = (newFilters: typeof filters) => {
    setFilters(newFilters);
    setShowFilters(false);
  };

  // Dialog States
  const [dialogOpen, setDialogOpen] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [dialogConfig, setDialogConfig] = useState<{
    title: string;
    description: string;
    type: 'create_order' | 'success';
    data?: any; // To hold order details
  } | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);

    try {
      const [inventoryData, abcData]: [InventoryData, ABCXYZItem[]] = await Promise.all([
        loadInventoryRecommendations(),
        loadABCXYZMatrix(),
      ]);

      setAbcMatrix(abcData);

      // Enrich inventory with ABC class
      const enriched = getInventoryWithABC(inventoryData, abcData);
      setInventory(enriched);

      // Set last updated using data date or fallback to today
      setLastUpdated(new Date().toISOString().split('T')[0]);
    } catch (err) {
      console.error('Failed to load inventory data:', err);
      setError('Failed to load inventory data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Pagination State
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 50;

  // Filter data (WITHOUT Slicing)
  const filteredData = useMemo(() => {
    // Reset page when filters change
    setCurrentPage(1);

    return inventory.filter((item: EnrichedInventory) => {
      // Global Filters
      if (selectedStore !== 'All Locations' && item.store_id !== selectedStore) return false;
      if (searchQuery && !item.product_name.toLowerCase().includes(searchQuery.toLowerCase()) && !item.sku_id.toLowerCase().includes(searchQuery.toLowerCase())) return false;

      // Local Filters
      if (priorityFilter !== 'All Priorities' && item.priority !== priorityFilter) return false;
      if (abcFilter !== 'ABC: All Classes') {
        const classMatch = abcFilter.replace('Class ', '');
        if (item.abc_class !== classMatch) return false;
      }

      // Advanced Filters
      if (filters.minStock && item.current_stock < Number(filters.minStock)) return false;
      if (filters.maxLeadTime && item.lead_time_days > Number(filters.maxLeadTime)) return false;
      if (filters.overstockOnly && !item.overstock_risk) return false;

      return true;
    });
  }, [inventory, selectedStore, searchQuery, priorityFilter, abcFilter, filters]);

  // Paginated Data
  const paginatedData = useMemo(() => {
    const start = (currentPage - 1) * itemsPerPage;
    return filteredData.slice(start, start + itemsPerPage);
  }, [filteredData, currentPage]);

  const totalPages = Math.ceil(filteredData.length / itemsPerPage);

  // Export Functionality
  const handleExport = () => {
    if (!filteredData.length) return;

    const headers = ['Store ID', 'SKU', 'Product Name', 'Current Stock', 'Reorder Point', 'Recommended Order', 'Priority', 'ABC Class', 'Status'];
    const csvContent = [
      headers.join(','),
      ...filteredData.map(item => [
        item.store_id,
        item.sku_id,
        `"${item.product_name.replace(/"/g, '""')}"`, // Escape quotes
        item.current_stock,
        item.reorder_point,
        item.recommended_order,
        item.priority,
        item.abc_class || '',
        getStatusLabel(item)
      ].join(','))
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `inventory_export_${new Date().toISOString().split('T')[0]}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Stats (computed on potentially filtered data or raw data? - Usually raw or store-filtered)
  const stats = useMemo(() => {
    // Stats currently respect STORE filter but ignore other filters to show overview
    const relevantItems = selectedStore === 'All Locations'
      ? inventory
      : inventory.filter((i: EnrichedInventory) => i.store_id === selectedStore);

    const highRisk = relevantItems.filter((i: EnrichedInventory) => i.priority === 'HIGH_RISK').length;
    const medium = relevantItems.filter((i: EnrichedInventory) => i.priority === 'MEDIUM').length;
    const low = relevantItems.filter((i: EnrichedInventory) => i.priority === 'LOW').length;
    const overstock = relevantItems.filter((i: EnrichedInventory) => i.overstock_risk).length;
    return { highRisk, medium, low, overstock, total: relevantItems.length };
  }, [inventory, selectedStore]);

  const getStatusColor = (priority: string) => {
    switch (priority) {
      case 'HIGH_RISK':
        return 'bg-red-100 text-red-700';
      case 'MEDIUM':
        return 'bg-yellow-100 text-yellow-700';
      default:
        return 'bg-green-100 text-green-700';
    }
  };

  const getStatusLabel = (item: EnrichedInventory) => {
    if (item.priority === 'HIGH_RISK') {
      return item.current_stock === 0 ? 'Out of Stock' : 'Low';
    }
    if (item.overstock_risk) return 'Overstock';
    if (item.priority === 'MEDIUM') return 'Medium';
    return 'Optimal';
  };

  const getStockPercentage = (current: number, reorderPoint: number) => {
    const maxStock = reorderPoint * 3;
    return Math.min((current / maxStock) * 100, 100);
  };

  const getStockColor = (item: EnrichedInventory) => {
    if (item.priority === 'HIGH_RISK') return 'bg-red-500';
    if (item.overstock_risk) return 'bg-orange-500';
    if (item.priority === 'MEDIUM') return 'bg-yellow-500';
    return 'bg-green-500';
  };

  const selectedItem = selectedRow
    ? inventory.find(item => `${item.store_id}-${item.sku_id}` === selectedRow)
    : null;

  // Actions
  const handleCreateOrder = (item?: EnrichedInventory) => {
    const itemsToOrder = item ? [item] : inventory.filter(i => i.priority === 'HIGH_RISK' && (selectedStore === 'All Locations' || i.store_id === selectedStore));
    const totalUnits = itemsToOrder.reduce((sum, i) => sum + i.recommended_order, 0);

    setDialogConfig({
      type: 'create_order',
      title: item ? 'Create Replenishment Order' : 'Bulk Replenishment',
      description: item
        ? `Create order for ${item.product_name} (${item.recommended_order} units)`
        : `Create orders for ${itemsToOrder.length} critical items (${totalUnits} total units) across locations.`,
      data: itemsToOrder
    });
    setDialogOpen(true);
  };

  const executeOrder = async () => {
    setProcessing(true);
    // Simulate API
    await new Promise(resolve => setTimeout(resolve, 1500));
    setProcessing(false);

    setDialogConfig({
      type: 'success',
      title: 'Order Created Successfully',
      description: `Purchase Order #${Math.floor(Math.random() * 90000) + 10000} has been sent to suppliers.`,
    });
  };

  if (error && inventory.length === 0) {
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
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Inventory Command Center</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {stats.total} SKUs • {stats.highRisk} Critical • {stats.overstock} Overstock
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 text-sm text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
          </button>
          <span className="text-sm text-gray-500 dark:text-gray-400">Updated: {lastUpdated}</span>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="text-sm text-gray-600 dark:text-gray-400">Critical (HIGH_RISK)</div>
          <div className="text-2xl font-bold text-red-600">{stats.highRisk}</div>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="text-sm text-gray-600 dark:text-gray-400">Medium Priority</div>
          <div className="text-2xl font-bold text-yellow-600">{stats.medium}</div>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="text-sm text-gray-600 dark:text-gray-400">Low Priority</div>
          <div className="text-2xl font-bold text-green-600">{stats.low}</div>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
          <div className="text-sm text-gray-600 dark:text-gray-400">Overstock Risk</div>
          <div className="text-2xl font-bold text-orange-600">{stats.overstock}</div>
        </div>
      </div>

      {/* Control Bar */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <select
              className="px-4 py-2 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#4318FF]"
              value={priorityFilter}
              onChange={(e) => setPriority(e.target.value)}
            >
              <option>All Priorities</option>
              <option value="HIGH_RISK">HIGH_RISK</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>

            <select
              className="px-4 py-2 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#4318FF]"
              value={abcFilter}
              onChange={(e) => setAbcFilter(e.target.value)}
            >
              <option>ABC: All Classes</option>
              <option>Class A</option>
              <option>Class B</option>
              <option>Class C</option>
            </select>

            <button
              onClick={() => setShowFilters(true)}
              className={`flex items-center gap-2 px-4 py-2 border rounded-lg text-sm hover:bg-gray-50 dark:hover:bg-gray-700 ${filters.minStock || filters.maxLeadTime || filters.overstockOnly
                  ? 'border-[#4318FF] text-[#4318FF] bg-[#4318FF]/5'
                  : 'border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300'
                }`}
            >
              <Filter size={16} />
              More Filters
            </button>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleExport}
              className="flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 rounded-lg text-sm hover:bg-gray-50 dark:hover:bg-gray-700"
            >
              <Download size={16} />
              Export
            </button>
            <button
              onClick={() => handleCreateOrder()}
              className="flex items-center gap-2 px-4 py-2 bg-[#4318FF] text-white rounded-lg text-sm hover:bg-[#3311DD]"
            >
              <Plus size={16} />
              Create Order
            </button>
          </div>
        </div>
      </div>

      {/* Master Table */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-[0px_4px_20px_rgba(0,0,0,0.05)] overflow-hidden">
        <div className="overflow-x-auto">
          {loading ? (
            <div className="p-8 text-center">
              <RefreshCw className="mx-auto animate-spin text-gray-400 mb-4" size={32} />
              <p className="text-gray-500 dark:text-gray-400">Loading inventory data...</p>
            </div>
          ) : (
            <table className="w-full text-sm min-w-[1000px]">
              <thead className="bg-gray-50 dark:bg-gray-700 sticky top-0">
                <tr>
                  <th className="px-6 py-4 text-left font-semibold text-gray-700 dark:text-gray-200">Product</th>
                  <th className="px-6 py-4 text-left font-semibold text-gray-700 dark:text-gray-200">Status</th>
                  <th className="px-6 py-4 text-left font-semibold text-gray-700 dark:text-gray-200">Current Stock</th>
                  <th className="px-6 py-4 text-left font-semibold text-gray-700 dark:text-gray-200">Reorder Point</th>
                  <th className="px-6 py-4 text-left font-semibold text-gray-700 dark:text-gray-200">Suggested Order</th>
                  <th className="px-6 py-4 text-left font-semibold text-gray-700 dark:text-gray-200">Class</th>
                  <th className="px-6 py-4"></th>
                </tr>
              </thead>
              <tbody>
                {paginatedData.map((item, index) => {
                  const stockPercentage = getStockPercentage(item.current_stock, item.reorder_point);
                  const isEven = index % 2 === 0;
                  const rowKey = `${item.store_id}-${item.sku_id}`;

                  return (
                    <tr
                      key={rowKey}
                      className={`border-t dark:border-gray-700 ${isEven ? 'bg-white dark:bg-gray-800' : 'bg-gray-50/50 dark:bg-gray-800/50'
                        } hover:bg-blue-50/50 dark:hover:bg-blue-900/10 cursor-pointer transition-colors`}
                      onClick={() => setSelectedRow(rowKey)}
                    >
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 bg-gray-100 dark:bg-gray-700 rounded-lg flex items-center justify-center text-lg">
                            📦
                          </div>
                          <div>
                            <div className="font-semibold text-gray-900 dark:text-white">{item.product_name}</div>
                            <div className="text-xs text-gray-500 dark:text-gray-400">{item.sku_id} • {item.store_id}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <Badge className={getStatusColor(item.priority)}>
                          {getStatusLabel(item)}
                        </Badge>
                      </td>
                      <td className="px-6 py-4">
                        <div className="space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-semibold dark:text-gray-200">{item.current_stock}</span>
                            <span className="text-gray-500 dark:text-gray-400">/ {item.reorder_point * 3}</span>
                          </div>
                          <div className="w-24 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                            <div
                              className={`h-full ${getStockColor(item)}`}
                              style={{ width: `${stockPercentage}%` }}
                            />
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="font-semibold text-gray-900 dark:text-white">{item.reorder_point}</div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">Safety: {item.safety_stock}</div>
                      </td>
                      <td className="px-6 py-4">
                        <div className={`font-semibold ${item.recommended_order > 0 ? 'text-[#4318FF] dark:text-[#6a4aff]' : 'text-gray-400'}`}>
                          {item.recommended_order}
                        </div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">Lead: {item.lead_time_days}d</div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex gap-1">
                          {item.abc_class && (
                            <Badge variant="outline" className="dark:border-gray-600 dark:text-gray-300">{item.abc_class}</Badge>
                          )}
                          {item.xyz_class && (
                            <Badge variant="outline" className="text-gray-500 dark:text-gray-400 dark:border-gray-600">{item.xyz_class}</Badge>
                          )}
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <button
                          className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleCreateOrder(item);
                          }}
                        >
                          <ChevronRight size={16} className="text-gray-400" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
        {!loading && filteredData.length > 0 && (
          <div className="bg-gray-50 dark:bg-gray-700/50 border-t dark:border-gray-700 px-6 py-4 flex items-center justify-between">
            <div className="text-sm text-gray-500 dark:text-gray-400">
              Showing {((currentPage - 1) * itemsPerPage) + 1} - {Math.min(currentPage * itemsPerPage, filteredData.length)} of {filteredData.length} items
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded-lg disabled:opacity-50 hover:bg-gray-100 dark:hover:bg-gray-600 dark:text-gray-200"
              >
                Previous
              </button>
              <span className="text-sm text-gray-600 dark:text-gray-300">
                Page {currentPage} of {totalPages}
              </span>
              <button
                onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                disabled={currentPage === totalPages}
                className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded-lg disabled:opacity-50 hover:bg-gray-100 dark:hover:bg-gray-600 dark:text-gray-200"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Detail Panel */}
      {selectedItem && !dialogOpen && (
        <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-bold text-gray-900 dark:text-white">Product Details</h3>
            <button
              onClick={() => setSelectedRow(null)}
              className="text-sm text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200"
            >
              Close
            </button>
          </div>
          <div className="grid grid-cols-3 gap-6">
            <div>
              <h4 className="text-sm font-semibold text-gray-600 dark:text-gray-400 mb-2">Basic Info</h4>
              <p className="font-medium dark:text-white">{selectedItem.product_name}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">{selectedItem.sku_id}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">Store: {selectedItem.store_id}</p>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-600 dark:text-gray-400 mb-2">Stock Status</h4>
              <p className="dark:text-gray-200">Current: <strong className="dark:text-white">{selectedItem.current_stock}</strong> units</p>
              <p className="dark:text-gray-200">Reorder Point: {selectedItem.reorder_point}</p>
              <p className="dark:text-gray-200">Safety Stock: {selectedItem.safety_stock}</p>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-600 dark:text-gray-400 mb-2">Recommendation</h4>
              <p className="text-[#4318FF] dark:text-[#6a4aff] font-semibold">Order {selectedItem.recommended_order} units</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">{selectedItem.recommendation}</p>
              <button
                onClick={() => handleCreateOrder(selectedItem)}
                className="mt-2 text-sm text-[#4318FF] dark:text-[#6a4aff] hover:underline"
              >
                Place Order Now
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Confirmation Dialog */}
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
            {dialogConfig?.type === 'create_order' ? (
              <>
                <button
                  onClick={() => setDialogOpen(false)}
                  disabled={processing}
                  className="px-4 py-2 text-sm font-semibold text-gray-600 hover:bg-gray-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  onClick={executeOrder}
                  disabled={processing}
                  className="flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white bg-[#4318FF] hover:bg-[#3311DD] rounded-lg"
                >
                  {processing && <RefreshCw size={14} className="animate-spin" />}
                  Confirm Order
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
      {/* Advanced Filters Dialog */}
      <Dialog open={showFilters} onOpenChange={setShowFilters}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Advanced Filters</DialogTitle>
            <DialogDescription>
              Refine your inventory view with specific criteria.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">Minimum Stock Level</label>
              <input
                type="number"
                placeholder="e.g. 50"
                className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-[#4318FF] dark:bg-gray-700 dark:border-gray-600"
                value={filters.minStock}
                onChange={(e) => setFilters(prev => ({ ...prev, minStock: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Max Lead Time (Days)</label>
              <input
                type="number"
                placeholder="e.g. 7"
                className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-[#4318FF] dark:bg-gray-700 dark:border-gray-600"
                value={filters.maxLeadTime}
                onChange={(e) => setFilters(prev => ({ ...prev, maxLeadTime: e.target.value }))}
              />
            </div>
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="overstock"
                className="w-4 h-4 text-[#4318FF] rounded"
                checked={filters.overstockOnly}
                onChange={(e) => setFilters(prev => ({ ...prev, overstockOnly: e.target.checked }))}
              />
              <label htmlFor="overstock" className="text-sm font-medium">
                Show Overstock Only
              </label>
            </div>
          </div>
          <DialogFooter>
            <button
              onClick={() => {
                setFilters({ minStock: '', maxLeadTime: '', overstockOnly: false });
                setShowFilters(false);
              }}
              className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg"
            >
              Reset
            </button>
            <button
              onClick={() => setShowFilters(false)}
              className="px-4 py-2 text-sm text-white bg-[#4318FF] hover:bg-[#3311DD] rounded-lg"
            >
              Apply Filters
            </button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
