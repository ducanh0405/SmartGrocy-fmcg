# Supabase GraphQL Integration Guide

**Complete guide to using GraphQL API with DataStorm BI Platform**

---

## 🚀 Quick Start

### Step 1: Enable GraphQL in Supabase

1. Go to **Database** → **Extensions**
2. Search for `pg_graphql`
3. Click **Enable** (if not already enabled)
4. GraphQL endpoint: `https://your-project.supabase.co/graphql/v1`

---

## 📡 GraphQL Endpoint

```
URL: https://uamwxnxzueqdwultduei.supabase.co/graphql/v1
Headers:
  apikey: <your_anon_key>
  Authorization: Bearer <your_anon_key>
```

---

## 🔍 Query Examples

### 1. Get Demand Forecasts

```graphql
query GetForecasts {
  demand_forecastsCollection(
    first: 100
    orderBy: {date: AscNullsLast}
  ) {
    edges {
      node {
        id
        forecast_id
        sku_id
        date
        prediction
        lower_bound
        upper_bound
        confidence_interval_width
        created_at
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

### 2. Get High-Risk Inventory Items

```graphql
query GetHighRiskInventory {
  inventory_recommendationsCollection(
    filter: {risk_level: {eq: "HIGH"}}
    first: 20
    orderBy: {recommended_order_qty: DescNullsLast}
  ) {
    edges {
      node {
        sku_id
        recommended_order_qty
        reorder_point
        safety_stock
        risk_level
        action
        days_until_stockout
      }
    }
  }
}
```

### 3. Get Pricing Opportunities

```graphql
query GetPricingOpportunities {
  pricing_strategiesCollection(
    first: 50
    orderBy: {expected_impact: DescNullsLast}
  ) {
    edges {
      node {
        sku_id
        current_price
        recommended_price
        price_change_pct
        strategy
        expected_impact
      }
    }
  }
}
```

### 4. Get Channel Performance

```graphql
query GetChannelAnalytics {
  channel_analyticsCollection(
    orderBy: {total_revenue: DescNullsLast}
  ) {
    edges {
      node {
        channel_name
        total_revenue
        revenue_share_pct
        avg_margin_pct
        growth_rate_pct
        updated_at
      }
    }
  }
}
```

### 5. Get ABC-XYZ Matrix by Segment

```graphql
query GetABCXYZBySegment($segment: String!) {
  abc_xyz_matrixCollection(
    filter: {abc_xyz_segment: {eq: $segment}}
    first: 100
  ) {
    edges {
      node {
        sku_id
        abc_class
        xyz_class
        abc_xyz_segment
        total_value
        coefficient_of_variation
        safety_stock_multiplier
      }
    }
  }
}

# Variables:
# {
#   "segment": "AX"
# }
```

### 6. Get Geographic Clusters

```graphql
query GetGeoClusters {
  geographic_clustersCollection {
    edges {
      node {
        city_name
        country
        latitude
        longitude
        geo_cluster_id
        distance_to_center_km
      }
    }
  }
}
```

### 7. Get Weather-Sensitive Categories

```graphql
query GetWeatherSensitive {
  weather_impactCollection(
    filter: {
      or: [
        {temp_sensitivity: {in: ["High", "Medium"]}}
        {rain_sensitivity: {in: ["High", "Medium"]}}
      ]
    }
  ) {
    edges {
      node {
        category_name
        temp_correlation
        rain_correlation
        temp_sensitivity
        rain_sensitivity
      }
    }
  }
}
```

### 8. Get Customer Segments

```graphql
query GetCustomerSegments($segment: String!) {
  customer_segmentsCollection(
    filter: {segment: {eq: $segment}}
    orderBy: {clv_npv: DescNullsLast}
    first: 100
  ) {
    edges {
      node {
        customer_id
        rfm_score
        segment
        recency_days
        frequency
        monetary
        clv_npv
      }
    }
  }
}

# Variables:
# {
#   "segment": "Champions"
# }
```

### 9. Get Latest LLM Insights

```graphql
query GetLLMInsights {
  llm_insightsCollection(
    first: 1
    orderBy: {timestamp: DescNullsLast}
  ) {
    edges {
      node {
        timestamp
        executive_summary
        key_findings
        recommendations
        risk_alerts
      }
    }
  }
}
```

---

## 🔄 Advanced Queries

### Pagination

```graphql
query GetForecastsPaginated($cursor: Cursor) {
  demand_forecastsCollection(
    first: 50
    after: $cursor
  ) {
    edges {
      node {
        sku_id
        date
        prediction
      }
    }
    pageInfo {
      hasNextPage
      hasPreviousPage
      startCursor
      endCursor
    }
  }
}
```

### Filtering with Multiple Conditions

```graphql
query GetInventoryFiltered {
  inventory_recommendationsCollection(
    filter: {
      and: [
        {risk_level: {in: ["HIGH", "CRITICAL"]}}
        {days_until_stockout: {lte: 7}}
      ]
    }
  ) {
    edges {
      node {
        sku_id
        risk_level
        days_until_stockout
        recommended_order_qty
      }
    }
  }
}
```

### Sorting & Limiting

```graphql
query GetTopSellingItems {
  abc_xyz_matrixCollection(
    first: 20
    orderBy: [
      {abc_class: AscNullsLast}
      {total_value: DescNullsLast}
    ]
  ) {
    edges {
      node {
        sku_id
        abc_class
        total_value
      }
    }
  }
}
```

---

## 📝 Mutations (Insert/Update/Delete)

### Insert New Forecast

```graphql
mutation InsertForecast($forecast: demand_forecastsInsertInput!) {
  insertIntodemand_forecastsCollection(objects: [$forecast]) {
    records {
      id
      sku_id
      prediction
    }
  }
}

# Variables:
# {
#   "forecast": {
#     "forecast_id": "FC_2024_SKU123",
#     "sku_id": "SKU123",
#     "date": "2024-02-01",
#     "prediction": 150,
#     "lower_bound": 100,
#     "upper_bound": 200,
#     "confidence_interval_width": 100
#   }
# }
```

### Update Pricing Strategy

```graphql
mutation UpdatePricing($sku: String!, $newPrice: BigFloat!) {
  updatepricing_strategiesCollection(
    filter: {sku_id: {eq: $sku}}
    set: {recommended_price: $newPrice}
  ) {
    records {
      sku_id
      recommended_price
    }
  }
}
```

### Delete Old Forecasts

```graphql
mutation DeleteOldForecasts($cutoffDate: Date!) {
  deleteFromdemand_forecastsCollection(
    filter: {date: {lt: $cutoffDate}}
  ) {
    records {
      id
    }
  }
}
```

---

## 🔌 Client Integration

### React/Next.js (urql)

```typescript
// lib/graphql-client.ts
import { createClient, cacheExchange, fetchExchange } from 'urql';

const client = createClient({
  url: 'https://uamwxnxzueqdwultduei.supabase.co/graphql/v1',
  fetchOptions: {
    headers: {
      apikey: process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
      authorization: `Bearer ${process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY}`,
    },
  },
  exchanges: [cacheExchange, fetchExchange],
});

export default client;
```

```typescript
// pages/forecasts.tsx
import { useQuery } from 'urql';

const GET_FORECASTS = `
  query GetForecasts {
    demand_forecastsCollection(first: 100) {
      edges {
        node {
          sku_id
          date
          prediction
        }
      }
    }
  }
`;

export default function Forecasts() {
  const [result] = useQuery({ query: GET_FORECASTS });

  if (result.fetching) return <div>Loading...</div>;
  if (result.error) return <div>Error: {result.error.message}</div>;

  const forecasts = result.data.demand_forecastsCollection.edges;

  return (
    <div>
      <h1>Demand Forecasts</h1>
      <table>
        {forecasts.map(({ node }) => (
          <tr key={node.sku_id}>
            <td>{node.sku_id}</td>
            <td>{node.date}</td>
            <td>{node.prediction}</td>
          </tr>
        ))}
      </table>
    </div>
  );
}
```

### Python (gql)

```python
# requirements.txt
# gql[all]

from gql import gql, Client
from gql.transport.requests import RequestsHTTPTransport

# Setup transport
transport = RequestsHTTPTransport(
    url='https://uamwxnxzueqdwultduei.supabase.co/graphql/v1',
    headers={
        'apikey': 'your_anon_key',
        'authorization': 'Bearer your_anon_key'
    }
)

# Create client
client = Client(transport=transport, fetch_schema_from_transport=True)

# Query forecasts
query = gql("""
    query GetForecasts {
        demand_forecastsCollection(first: 100) {
            edges {
                node {
                    sku_id
                    date
                    prediction
                }
            }
        }
    }
""")

result = client.execute(query)
forecasts = result['demand_forecastsCollection']['edges']

for edge in forecasts:
    print(f"{edge['node']['sku_id']}: {edge['node']['prediction']}")
```

### cURL

```bash
curl -X POST \
  https://uamwxnxzueqdwultduei.supabase.co/graphql/v1 \
  -H 'apikey: your_anon_key' \
  -H 'Authorization: Bearer your_anon_key' \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "query { demand_forecastsCollection(first: 10) { edges { node { sku_id prediction } } } }"
  }'
```

---

## 🎯 Real-Time Subscriptions

### Subscribe to New Forecasts

```graphql
subscription OnNewForecast {
  demand_forecastsCollection {
    edges {
      node {
        sku_id
        date
        prediction
      }
    }
  }
}
```

### React Implementation

```typescript
import { useSubscription } from 'urql';

const NEW_FORECAST_SUB = `
  subscription OnNewForecast {
    demand_forecastsCollection {
      edges {
        node {
          sku_id
          prediction
        }
      }
    }
  }
`;

function ForecastsRealtime() {
  const [result] = useSubscription({ query: NEW_FORECAST_SUB });

  if (!result.data) return <div>Waiting for data...</div>;

  return (
    <div>
      <h2>Latest Forecast</h2>
      <p>{result.data.demand_forecastsCollection.edges[0].node.sku_id}</p>
    </div>
  );
}
```

---

## 🔐 Security with Row Level Security (RLS)

GraphQL automatically respects RLS policies!

### Example: User-Specific Data

```sql
-- In Supabase SQL Editor
CREATE POLICY "Users see own forecasts"
  ON demand_forecasts
  FOR SELECT
  USING (auth.uid() = user_id);
```

Then GraphQL query automatically filters:
```graphql
query MyForecasts {
  demand_forecastsCollection {
    edges {
      node {
        # Only returns forecasts for authenticated user
        sku_id
        prediction
      }
    }
  }
}
```

---

## 📊 Introspection & Schema Explorer

### Get Schema

```graphql
query IntrospectionQuery {
  __schema {
    types {
      name
      fields {
        name
        type {
          name
        }
      }
    }
  }
}
```

### Explore in GraphiQL

1. Go to: `https://uamwxnxzueqdwultduei.supabase.co/graphql/v1`
2. Add headers:
   ```
   apikey: your_anon_key
   authorization: Bearer your_anon_key
   ```
3. Use built-in documentation explorer

---

## ⚡ Performance Tips

### 1. Request Only Needed Fields

```graphql
# ❌ Bad - Over-fetching
query {
  demand_forecastsCollection {
    edges {
      node {
        id
        forecast_id
        sku_id
        date
        prediction
        lower_bound
        upper_bound
        # ... all fields
      }
    }
  }
}

# ✅ Good - Minimal fields
query {
  demand_forecastsCollection {
    edges {
      node {
        sku_id
        prediction
      }
    }
  }
}
```

### 2. Use Pagination

```graphql
query {
  demand_forecastsCollection(first: 50, after: $cursor) {
    edges {
      node {
        sku_id
      }
    }
    pageInfo {
      endCursor
      hasNextPage
    }
  }
}
```

### 3. Filter Early

```graphql
# Filter on server-side
query {
  demand_forecastsCollection(
    filter: {date: {gte: "2024-01-01"}}
  ) {
    edges {
      node {
        sku_id
        prediction
      }
    }
  }
}
```

---

## 🆚 GraphQL vs REST API

| Feature | GraphQL | REST API |
|---------|---------|----------|
| **Endpoint** | Single (`/graphql/v1`) | Multiple (`/rest/v1/table`) |
| **Over-fetching** | No (request exact fields) | Yes (returns all columns) |
| **Under-fetching** | No (get related data in 1 query) | Yes (multiple requests) |
| **Type Safety** | Built-in schema | Manual validation |
| **Real-time** | Subscriptions | Supabase Realtime |
| **Caching** | Complex | Simple (HTTP cache) |

---

## 🔧 Troubleshooting

### Error: "pg_graphql extension not found"

**Solution**: Enable in Database → Extensions

### Error: "permission denied for table"

**Solution**: Check RLS policies and authentication

### Error: "relation does not exist"

**Solution**: Ensure tables created in Supabase

---

## 📚 Complete Example App

```typescript
// app/page.tsx
'use client';

import{ useState } from 'react';
import { useQuery, useMutation } from 'urql';

const GET_FORECASTS = `
  query GetForecasts {
    demand_forecastsCollection(first: 100) {
      edges {
        node {
          id
          sku_id
          date
          prediction
          lower_bound
          upper_bound
        }
      }
    }
  }
`;

export default function Dashboard() {
  const [result] = useQuery({ query: GET_FORECASTS });

  if (result.fetching) return <div>Loading forecasts...</div>;
  if (result.error) return <div>Error: {result.error.message}</div>;

  const forecasts = result.data.demand_forecastsCollection.edges;

  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold mb-4">Demand Forecasts</h1>
      
      <table className="w-full">
        <thead>
          <tr>
            <th>SKU</th>
            <th>Date</th>
            <th>Prediction</th>
            <th>Range</th>
          </tr>
        </thead>
        <tbody>
          {forecasts.map(({ node }) => (
            <tr key={node.id}>
              <td>{node.sku_id}</td>
              <td>{node.date}</td>
              <td>{node.prediction}</td>
              <td>{node.lower_bound} - {node.upper_bound}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

---

## ✅ Summary

**GraphQL Benefits**:
- ✅ Single endpoint
- ✅ Flexible queries
- ✅ No over/under-fetching
- ✅ Real-time subscriptions
- ✅ Type-safe
- ✅ Self-documenting

**Best For**:
- Complex dashboards
- Mobile apps (reduce bandwidth)
- Real-time features
- Type-safe TypeScript apps

---

**Last Updated**: December 30, 2024  
**GraphQL Endpoint**: `https://uamwxnxizeqdwultduei.supabase.co/graphql/v1`
