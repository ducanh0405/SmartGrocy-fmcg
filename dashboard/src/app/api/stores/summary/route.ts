import { NextResponse } from 'next/server';
import { readFileSync } from 'fs';
import path from 'path';

interface InventoryItem {
    store_id: string;
    sku_id: string;
    current_stock: number;
    reorder_point: number;
    priority: string;
}

interface PricingStrategy {
    store_id: string;
    current_price: number;
    recommended_price: number;
}

function getInventoryStatus(item: InventoryItem): 'CRITICAL' | 'WARNING' | 'HEALTHY' {
    if (item.priority === 'HIGH_RISK') return 'CRITICAL';
    if (item.current_stock <= item.reorder_point) return 'WARNING';
    return 'HEALTHY';
}

export async function GET(request: Request) {
    try {
        const { searchParams } = new URL(request.url);
        const storeId = searchParams.get('storeId');

        if (!storeId) {
            return NextResponse.json({
                success: false,
                error: 'Store ID is required'
            }, { status: 400 });
        }

        // Load inventory data
        const inventoryPath = path.join(process.cwd(), '..', 'data', '5_business', 'inventory_recommendations.json');
        const inventoryData = JSON.parse(readFileSync(inventoryPath, 'utf-8'));
        const storeInventory = (inventoryData.recommendations || []).filter((item: InventoryItem) => item.store_id === storeId);

        // Calculate inventory status counts
        const critical = storeInventory.filter((i: InventoryItem) => getInventoryStatus(i) === 'CRITICAL').length;
        const warning = storeInventory.filter((i: InventoryItem) => getInventoryStatus(i) === 'WARNING').length;
        const healthy = storeInventory.filter((i: InventoryItem) => getInventoryStatus(i) === 'HEALTHY').length;

        // Load pricing data for revenue estimation
        const pricingPath = path.join(process.cwd(), '..', 'data', '5_business', 'pricing_recommendations.json');
        const pricingData = JSON.parse(readFileSync(pricingPath, 'utf-8'));
        const storePricing = (pricingData.pricing_strategies || []).filter((item: PricingStrategy) => item.store_id === storeId);

        // Estimate today's revenue (simulated based on average price * estimated daily sales)
        // This is a simplified calculation for demo purposes
        const avgPrice = storePricing.length > 0
            ? storePricing.reduce((sum: number, item: PricingStrategy) => sum + item.current_price, 0) / storePricing.length
            : 10;

        // Simulate daily revenue (random multiplier for variation between stores)
        const dailySalesMultiplier = 50 + Math.random() * 100; // 50-150 items sold per day
        const revenueToday = Math.round(avgPrice * dailySalesMultiplier * 10) / 10; // Round to 1 decimal

        // Determine overall status
        let status: 'good' | 'warning' | 'critical' = 'good';
        if (critical > 5) status = 'critical';
        else if (critical > 0 || warning > 10) status = 'warning';

        return NextResponse.json({
            success: true,
            data: {
                storeId,
                revenueToday,
                inventory: {
                    critical,
                    warning,
                    healthy,
                    total: storeInventory.length
                },
                status,
                alerts: critical > 5 ? [`${critical} items need immediate reorder`] : []
            }
        });

    } catch (error) {
        console.error('Error loading store summary:', error);
        return NextResponse.json({
            success: false,
            error: 'Failed to load store summary',
            data: null
        }, { status: 500 });
    }
}
