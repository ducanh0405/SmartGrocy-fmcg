// TypeScript interfaces for DataStorm dashboard data

// ============== Demand Forecasting ==============
export interface ForecastPrediction {
    store_id: string;
    sku_id: string;
    date: string;
    q_02: number;  // 2% quantile (lower bound)
    q_50: number;  // Median prediction
    q_98: number;  // 98% quantile (upper bound)
}

export interface DemandForecastData {
    forecast_date: string;
    predictions: ForecastPrediction[];
}

// ============== Inventory Management ==============
export type InventoryPriority = 'HIGH_RISK' | 'MEDIUM' | 'LOW';

export interface InventoryRecommendation {
    store_id: string;
    sku_id: string;
    product_name: string;
    current_stock: number;
    reorder_point: number;
    safety_stock: number;
    recommended_order: number;
    priority: InventoryPriority;
    recommendation: string;
    lead_time_days: number;
    overstock_risk: boolean;
}

export interface InventoryData {
    generated_date: string;
    recommendations: InventoryRecommendation[];
}

// ============== Dynamic Pricing ==============
export type PricingStrategy = 'INCREASE' | 'DECREASE' | 'MAINTAIN';

export interface PricingRecommendation {
    store_id: string;
    sku_id: string;
    product_name: string;
    current_price: number;
    recommended_price: number;
    strategy: PricingStrategy;
    price_elasticity: number;
    revenue_change: number;
    confidence: number;
    reason: string;
}

export interface PricingData {
    generated_date: string;
    pricing_strategies: PricingRecommendation[];
}

// ============== ABC-XYZ Analysis ==============
export type ABCClass = 'A' | 'B' | 'C';
export type XYZClass = 'X' | 'Y' | 'Z';

export interface ABCXYZItem {
    sku_id: string;
    total_value: number;
    value_pct: number;
    cumulative_pct: number;
    abc_class: ABCClass;
    priority: number;
    control_level: string;
    review_frequency: string;
    target_service_level: number;
    xyz_class: XYZClass;
    cv: number;
    volatility_score: number;
    predictability_index: number;
    abc_xyz_segment: string;
    inventory_strategy: string;
    safety_stock_multiplier: number;
}

// ============== Weather Impact ==============
export interface CategoryWeatherImpact {
    temp_correlation: number;
    rain_correlation: number;
    temp_sensitivity: string;
    rain_sensitivity: string;
    optimal_temp_range: string;
    rain_impact: {
        'No Rain': number;
        'Light': number;
        'Moderate': number;
        'Heavy': number;
    };
}

export interface WeatherImpactData {
    impact_analysis: {
        overall_correlation: {
            temperature: number;
            rainfall: number;
        };
        by_category: Record<string, CategoryWeatherImpact>;
    };
}

// ============== Daily Insights ==============
export interface KeyFinding {
    category: string;
    severity: string;
    title: string;
    description: string;
}

export interface RiskAlert {
    severity: 'CRITICAL' | 'WARNING' | 'INFO';
    title: string;
    description: string;
    action_required: string;
}

export interface DailyInsightsData {
    generated_date: string;
    insights: {
        executive_summary: string;
        key_findings: KeyFinding[];
        risk_alerts: RiskAlert[];
        opportunities: unknown[];
    };
    metadata: {
        llm_model: string;
        forecast_count: number;
        inventory_count: number;
        pricing_count: number;
    };
}

// ============== Dashboard Aggregated Types ==============
export interface KPIData {
    totalRevenue: number;
    revenueChange: number;
    activeSKUs: number;
    skuChange: number;
    criticalAlerts: number;
    alertsChange: number;
    avgOrderValue: number;
    orderValueChange: number;
}

export interface DashboardAlert {
    product: string;
    issue: string;
    severity: 'high' | 'medium' | 'low';
    priority: InventoryPriority;
    recommendedOrder: number;
}

export interface DataMetadata {
    lastUpdated: string;
    forecastCount: number;
    inventoryCount: number;
    pricingCount: number;
}
