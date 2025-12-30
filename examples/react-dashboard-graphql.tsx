/**
 * DataStorm Dashboard - React Component Example
 * Using GraphQL with urql client
 * 
 * Install: npm install urql graphql
 */

'use client';

import { useState } from 'react';
import { useQuery } from 'urql';

// GraphQL Queries
const GET_DASHBOARD_DATA = `
  query GetDashboardData {
    # Forecasts
    demand_forecastsCollection(first: 10, orderBy: {date: DescNullsLast}) {
      edges {
        node {
          sku_id
          date
          prediction
          lower_bound
          upper_bound
        }
      }
    }
    
    # High-risk inventory
    inventory_recommendationsCollection(
      filter: {risk_level: {eq: "HIGH"}}
      first: 5
    ) {
      edges {
        node {
          sku_id
          risk_level
          recommended_order_qty
          days_until_stockout
        }
      }
    }
    
    # Channel performance
    channel_analyticsCollection(orderBy: {total_revenue: DescNullsLast}) {
      edges {
        node {
          channel_name
          total_revenue
          revenue_share_pct
          avg_margin_pct
        }
      }
    }
    
    # Customer segments
    customer_segmentsCollection(
      filter: {segment: {eq: "Champions"}}
      first: 5
      orderBy: {clv_npv: DescNullsLast}
    ) {
      edges {
        node {
          customer_id
          segment
          monetary
          clv_npv
        }
      }
    }
  }
`;

export default function DataStormDashboard() {
    const [result] = useQuery({ query: GET_DASHBOARD_DATA });

    if (result.fetching) {
        return (
            <div className="flex items-center justify-center h-screen">
                <div className="text-xl">Loading DataStorm BI Dashboard...</div>
            </div>
        );
    }

    if (result.error) {
        return (
            <div className="p-8 bg-red-50 text-red-800">
                <h2 className="text-2xl font-bold mb-2">Error Loading Dashboard</h2>
                <p>{result.error.message}</p>
            </div>
        );
    }

    const {
        demand_forecastsCollection,
        inventory_recommendationsCollection,
        channel_analyticsCollection,
        customer_segmentsCollection
    } = result.data;

    return (
        <div className="min-h-screen bg-gray-50 p-8">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-4xl font-bold text-gray-900 mb-2">
                    DataStorm BI Dashboard
                </h1>
                <p className="text-gray-600">
                    Real-time business intelligence powered by GraphQL
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Demand Forecasts */}
                <div className="bg-white rounded-lg shadow p-6">
                    <h2 className="text-2xl font-bold mb-4 text-blue-600">
                        📈 Latest Forecasts
                    </h2>
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="border-b">
                                    <th className="text-left p-2">SKU</th>
                                    <th className="text-left p-2">Date</th>
                                    <th className="text-right p-2">Prediction</th>
                                    <th className="text-right p-2">Range</th>
                                </tr>
                            </thead>
                            <tbody>
                                {demand_forecastsCollection.edges.map(({ node }) => (
                                    <tr key={node.sku_id + node.date} className="border-b hover:bg-gray-50">
                                        <td className="p-2 font-mono text-sm">{node.sku_id}</td>
                                        <td className="p-2">{node.date}</td>
                                        <td className="p-2 text-right font-bold">{node.prediction}</td>
                                        <td className="p-2 text-right text-sm text-gray-600">
                                            {node.lower_bound} - {node.upper_bound}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>

                {/* High-Risk Inventory */}
                <div className="bg-white rounded-lg shadow p-6">
                    <h2 className="text-2xl font-bold mb-4 text-red-600">
                        ⚠️ High-Risk Inventory
                    </h2>
                    <div className="space-y-3">
                        {inventory_recommendationsCollection.edges.map(({ node }) => (
                            <div
                                key={node.sku_id}
                                className="border-l-4 border-red-500 bg-red-50 p-4 rounded"
                            >
                                <div className="flex justify-between items-start">
                                    <div>
                                        <div className="font-mono font-bold">{node.sku_id}</div>
                                        <div className="text-sm text-gray-600 mt-1">
                                            {node.days_until_stockout} days until stockout
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <div className="text-sm text-gray-600">Order Qty</div>
                                        <div className="text-xl font-bold text-red-600">
                                            {node.recommended_order_qty}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Channel Performance */}
                <div className="bg-white rounded-lg shadow p-6">
                    <h2 className="text-2xl font-bold mb-4 text-green-600">
                        📺 Channel Performance
                    </h2>
                    <div className="space-y-4">
                        {channel_analyticsCollection.edges.map(({ node }) => (
                            <div key={node.channel_name} className="border-b pb-4 last:border-0">
                                <div className="flex justify-between items-center mb-2">
                                    <h3 className="font-bold text-lg">{node.channel_name}</h3>
                                    <span className="text-2xl font-bold text-green-600">
                                        ${(node.total_revenue / 1000000).toFixed(2)}M
                                    </span>
                                </div>
                                <div className="flex gap-4 text-sm">
                                    <div>
                                        <span className="text-gray-600">Share: </span>
                                        <span className="font-semibold">{node.revenue_share_pct.toFixed(1)}%</span>
                                    </div>
                                    <div>
                                        <span className="text-gray-600">Margin: </span>
                                        <span className="font-semibold">{node.avg_margin_pct.toFixed(1)}%</span>
                                    </div>
                                </div>
                                {/* Progress bar */}
                                <div className="mt-2 h-2 bg-gray-200 rounded">
                                    <div
                                        className="h-full bg-green-500 rounded"
                                        style={{ width: `${node.revenue_share_pct}%` }}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Customer Segments */}
                <div className="bg-white rounded-lg shadow p-6">
                    <h2 className="text-2xl font-bold mb-4 text-purple-600">
                        👑 Top Champions
                    </h2>
                    <div className="space-y-3">
                        {customer_segmentsCollection.edges.map(({ node }, index) => (
                            <div
                                key={node.customer_id}
                                className="flex items-center gap-4 p-3 bg-purple-50 rounded"
                            >
                                <div className="flex-shrink-0 w-8 h-8 bg-purple-600 text-white rounded-full flex items-center justify-center font-bold">
                                    {index + 1}
                                </div>
                                <div className="flex-grow">
                                    <div className="font-mono font-bold">{node.customer_id}</div>
                                    <div className="text-sm text-gray-600">
                                        Lifetime Value: ${node.clv_npv?.toFixed(0) || 'N/A'}
                                    </div>
                                </div>
                                <div className="text-right">
                                    <div className="text-xl font-bold text-purple-600">
                                        ${(node.monetary / 1000).toFixed(1)}K
                                    </div>
                                    <div className="text-xs text-gray-600">Total Spend</div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            {/* Footer */}
            <div className="mt-8 text-center text-gray-500 text-sm">
                <p>Powered by DataStorm BI Platform | Real-time via Supabase GraphQL</p>
            </div>
        </div>
    );
}


// Setup file: lib/graphql-client.ts
export const setupGraphQLClient = () => {
    const { createClient, cacheExchange, fetchExchange } = require('urql');

    return createClient({
        url: 'https://uamwxnxzueqdwultduei.supabase.co/graphql/v1',
        fetchOptions: {
            headers: {
                apikey: process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
                authorization: `Bearer ${process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY}`,
            },
        },
        exchanges: [cacheExchange, fetchExchange],
    });
};
