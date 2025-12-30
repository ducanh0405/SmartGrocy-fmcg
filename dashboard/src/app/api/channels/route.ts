import { NextResponse } from 'next/server';
import { readFileSync } from 'fs';
import path from 'path';

export async function GET() {
  try {
    const filePath = path.join(process.cwd(), '..', 'data', '5_business', 'channel_analytics.json');
    const data = JSON.parse(readFileSync(filePath, 'utf-8'));
    
    return NextResponse.json({
      success: true,
      data: data.metrics || {}
    });
  } catch (error) {
    return NextResponse.json({
      success: false,
      error: 'Failed to load channel data',
      data: {}
    }, { status: 500 });
  }
}