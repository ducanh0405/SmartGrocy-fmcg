import { NextResponse } from 'next/server';
import { readFileSync } from 'fs';
import path from 'path';

export async function GET() {
  try {
    const filePath = path.join(process.cwd(), '..', 'data', '5_business', 'pricing_recommendations.json');
    const data = JSON.parse(readFileSync(filePath, 'utf-8'));
    
    return NextResponse.json({
      success: true,
      count: data.pricing_strategies?.length || 0,
      data: data.pricing_strategies || []
    });
  } catch (error) {
    return NextResponse.json({
      success: false,
      error: 'Failed to load pricing data',
      data: []
    }, { status: 500 });
  }
}