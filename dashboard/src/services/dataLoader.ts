import type {
    DemandForecastData,
    InventoryData,
    PricingData,
    ABCXYZItem,
    WeatherImpactData,
    DailyInsightsData,
    KPIData,
    DashboardAlert,
    DataMetadata,
    InventoryRecommendation,
    PricingRecommendation,
} from './types';

// Base path for data files
const DATA_BASE_PATH = '/data';

// ============== Generic Data Loaders ==============

async function loadJsonData<T>(filename: string): Promise<T> {
    const response = await fetch(`${DATA_BASE_PATH}/${filename}`);
    if (!response.ok) {
        throw new Error(`Failed to load ${filename}: ${response.statusText}`);
    }
    return response.json();
}

async function loadCsvData(filename: string): Promise<string> {
    const response = await fetch(`${DATA_BASE_PATH}/${filename}`);
    if (!response.ok) {
        throw new Error(`Failed to load ${filename}: ${response.statusText}`);
    }
    return response.text();
}

function parseCsv<T>(csvText: string): T[] {
    const lines = csvText.trim().split('\n');
    if (lines.length < 2) return [];

    const headers = lines[0].split(',').map(h => h.trim().replace(/"/g, ''));

    return lines.slice(1).map(line => {
        // Handle quoted values with commas
        const values: string[] = [];
        let current = '';
        let inQuotes = false;

        for (const char of line) {
            if (char === '"') {
                inQuotes = !inQuotes;
            } else if (char === ',' && !inQuotes) {
                values.push(current.trim());
                current = '';
            } else {
                current += char;
            }
        }
        values.push(current.trim());

        const obj: Record<string, unknown> = {};
        headers.forEach((header, index) => {
            const value = values[index]?.replace(/"/g, '') ?? '';
            // Try to parse as number
            const num = parseFloat(value);
            obj[header] = isNaN(num) ? value : num;
        });

        return obj as T;
    });
}

// ============== Specific Data Loaders ==============

export async function loadDemandForecasts(): Promise<DemandForecastData> {
    return loadJsonData<DemandForecastData>('demand_forecasts.json');
}

export async function loadInventoryRecommendations(): Promise<InventoryData> {
    return loadJsonData<InventoryData>('inventory_recommendations.json');
}

export async function loadPricingRecommendations(): Promise<PricingData> {
    return loadJsonData<PricingData>('pricing_recommendations.json');
}

export async function loadABCXYZMatrix(): Promise<ABCXYZItem[]> {
    const csvText = await loadCsvData('abc_xyz_matrix.csv');
    return parseCsv<ABCXYZItem>(csvText);
}

export async function loadWeatherImpact(): Promise<WeatherImpactData> {
    return loadJsonData<WeatherImpactData>('weather_impact.json');
}

export async function loadDailyInsights(): Promise<DailyInsightsData | null> {
    try {
        // Try to load the most recent insights file
        return loadJsonData<DailyInsightsData>('daily_insights.json');
    } catch {
        return null;
    }
}

// ============== Aggregation Functions ==============

export function computeKPIs(
    inventory: InventoryData,
    pricing: PricingData
): KPIData {
    const recommendations = inventory.recommendations;

    // Count total inventory items (not unique SKUs)
    const activeSKUs = recommendations.length;

    // Count critical alerts
    const criticalAlerts = recommendations.filter(
        r => r.priority === 'HIGH_RISK'
    ).length;

    // Calculate total potential revenue from pricing
    const totalRevenue = pricing.pricing_strategies.reduce(
        (sum, p) => sum + (p.current_price * 100), // Assume 100 units average
        0
    );

    // Calculate revenue change from pricing recommendations
    const revenueChange = pricing.pricing_strategies.reduce(
        (sum, p) => sum + p.revenue_change,
        0
    ) / pricing.pricing_strategies.length;

    return {
        totalRevenue: Math.round(totalRevenue),
        revenueChange: Math.round(revenueChange * 10) / 10,
        activeSKUs,
        skuChange: 0, // Would need historical data
        criticalAlerts,
        alertsChange: 0, // Would need historical data
        avgOrderValue: totalRevenue / activeSKUs,
        orderValueChange: 0,
    };
}

export function getTopAlerts(
    inventory: InventoryData,
    limit = 5
): DashboardAlert[] {
    return inventory.recommendations
        .filter(r => r.priority === 'HIGH_RISK' || r.priority === 'MEDIUM')
        .sort((a, b) => {
            // Sort by priority (HIGH_RISK first) then by stock level
            const priorityOrder = { HIGH_RISK: 0, MEDIUM: 1, LOW: 2 };
            const priorityDiff = priorityOrder[a.priority] - priorityOrder[b.priority];
            if (priorityDiff !== 0) return priorityDiff;
            return a.current_stock - b.current_stock;
        })
        .slice(0, limit)
        .map(r => ({
            product: r.product_name,
            issue: r.priority === 'HIGH_RISK'
                ? (r.current_stock === 0 ? 'Out of Stock' : 'Stockout Risk')
                : r.overstock_risk ? 'Overstock' : 'Low Stock',
            severity: r.priority === 'HIGH_RISK' ? 'high' : 'medium',
            priority: r.priority,
            recommendedOrder: r.recommended_order,
        }));
}

export function getTopPricingRecommendations(
    pricing: PricingData,
    limit = 4
): PricingRecommendation[] {
    return pricing.pricing_strategies
        .filter(p => p.strategy !== 'MAINTAIN')
        .sort((a, b) => Math.abs(b.revenue_change) - Math.abs(a.revenue_change))
        .slice(0, limit);
}

export function getInventoryWithABC(
    inventory: InventoryData,
    abcMatrix: ABCXYZItem[]
): (InventoryRecommendation & { abc_class?: string; xyz_class?: string })[] {
    const abcMap = new Map(abcMatrix.map(item => [item.sku_id, item]));

    return inventory.recommendations.map(rec => {
        const abc = abcMap.get(rec.sku_id);
        return {
            ...rec,
            abc_class: abc?.abc_class,
            xyz_class: abc?.xyz_class,
        };
    });
}

export function getDataMetadata(
    inventory: InventoryData,
    pricing: PricingData
): DataMetadata {
    // Use current date if no date in data
    const today = new Date().toISOString().split('T')[0];
    return {
        lastUpdated: inventory.generated_date || pricing.generated_date || today,
        forecastCount: 0, // Would need actual forecast data
        inventoryCount: inventory.recommendations.length,
        pricingCount: pricing.pricing_strategies.length,
    };
}

// ============== Aggregate Sales Data for Charts ==============

export interface SalesChartData {
    month: string;
    sales: number;
    forecast: number;
    lowerBound: number;
    upperBound: number;
}

export function aggregateSalesData(
    forecasts: DemandForecastData,
    storeId?: string
): SalesChartData[] {
    const monthlyData = new Map<string, { sales: number; lower: number; upper: number; count: number }>();

    forecasts.predictions
        .filter(p => !storeId || p.store_id === storeId)
        .forEach(p => {
            const date = new Date(p.date);
            const monthKey = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;

            const existing = monthlyData.get(monthKey) || { sales: 0, lower: 0, upper: 0, count: 0 };
            existing.sales += p.q_50;
            existing.lower += p.q_02;
            existing.upper += p.q_98;
            existing.count += 1;
            monthlyData.set(monthKey, existing);
        });

    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

    return Array.from(monthlyData.entries())
        .sort(([a], [b]) => a.localeCompare(b))
        .slice(-7) // Last 7 months
        .map(([key, data]) => {
            const monthIndex = parseInt(key.split('-')[1]) - 1;
            return {
                month: months[monthIndex],
                sales: Math.round(data.sales),
                forecast: Math.round(data.sales * 0.95), // Simulate forecast (slightly lower)
                lowerBound: Math.round(data.lower),
                upperBound: Math.round(data.upper),
            };
        });
}
