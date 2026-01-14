"""
Generate Mock Neo4j Analytics Data for Testing

Creates realistic mock data for the 3 core analytics use cases
when Neo4j is not available for testing.
"""

import random
from pathlib import Path

import numpy as np
import pandas as pd

# Mock data parameters
N_PRODUCTS = 100
N_STORES = 50
N_LOCATIONS = 10
RANDOM_SEED = 42

np.random.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)


def generate_mock_cross_sell_data():
    """Generate mock cross-selling recommendations"""
    products = [f"Product_{i:03d}" for i in range(N_PRODUCTS)]
    product_names = [
        "Coca Cola 2L",
        "Pepsi Max 1.5L",
        "Lays Classic 150g",
        "Doritos Nacho 200g",
        "Mars Bar 50g",
        "Snickers 50g",
        "Pringles Original 165g",
        "Cheetos 200g",
        "Red Bull 250ml",
        "Monster Energy 500ml",
        "Oreo Cookies 154g",
        "Chips Ahoy 150g",
        "KitKat 45g",
        "Twix 50g",
        "Milky Way 50g",
        "Bounty 57g",
        "Haribo Goldbears 200g",
        "Sour Patch Kids 165g",
        "Skittles 200g",
        "M&M's 200g",
    ] * 5  # Repeat to fill 100 products

    cross_sell_pairs = []

    # Generate realistic cross-selling pairs
    for i in range(len(products)):
        for j in range(
            i + 1, min(i + 6, len(products))
        ):  # Each product pairs with 5 others
            stores_both = random.randint(3, 25)  # 3-25 stores sell both
            strength = stores_both / N_STORES  # Normalize by total stores

            cross_sell_pairs.append(
                {
                    "product1_sku": products[i],
                    "product1_name": product_names[i],
                    "product2_sku": products[j],
                    "product2_name": product_names[j],
                    "stores_both": stores_both,
                    "cross_sell_strength": strength,
                }
            )

    # Sort by strength and take top 100
    df = pd.DataFrame(cross_sell_pairs)
    df = df.sort_values("cross_sell_strength", ascending=False).head(100)
    df = df.reset_index(drop=True)

    return df


def generate_mock_store_similarity_data():
    """Generate mock store similarity clusters"""
    cities = [
        "New York",
        "Los Angeles",
        "Chicago",
        "Houston",
        "Phoenix",
        "Philadelphia",
        "San Antonio",
        "San Diego",
        "Dallas",
        "San Jose",
        "Austin",
        "Jacksonville",
        "Fort Worth",
        "Columbus",
        "Charlotte",
        "San Francisco",
        "Indianapolis",
        "Seattle",
        "Denver",
        "Boston",
    ]

    store_pairs = []

    # Generate realistic store similarity pairs
    for i in range(N_STORES):
        for j in range(i + 1, min(i + 4, N_STORES)):  # Each store similar to 3 others
            similarity = random.uniform(0.2, 0.8)  # 20-80% similarity
            common_products = int(similarity * 80) + random.randint(
                5, 15
            )  # Scale with similarity

            store_pairs.append(
                {
                    "store1_id": f"STORE_{i:03d}",
                    "store1_city": random.choice(cities),
                    "store2_id": f"STORE_{j:03d}",
                    "store2_city": random.choice(cities),
                    "similarity": similarity,
                    "common_products": common_products,
                }
            )

    df = pd.DataFrame(store_pairs)
    df = df[df["similarity"] >= 0.3].head(50)  # Filter for meaningful similarities
    df = df.sort_values("similarity", ascending=False).reset_index(drop=True)

    return df


def generate_mock_inventory_transfer_data():
    """Generate mock inventory transfer opportunities"""
    cities = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix"]
    products = [
        "Coca Cola 2L",
        "Pepsi Max 1.5L",
        "Lays Classic 150g",
        "Doritos Nacho 200g",
        "Mars Bar 50g",
        "Snickers 50g",
        "Red Bull 250ml",
        "Monster Energy 500ml",
    ]

    transfers = []

    # Generate transfer opportunities
    for _ in range(25):  # 25 opportunities
        location = random.choice(cities)
        product_name = random.choice(products)

        # Generate realistic sales figures
        high_sales = random.uniform(15000, 50000)  # High demand store
        low_sales = high_sales * random.uniform(
            0.3, 0.6
        )  # Low demand store (30-60% of high)

        sales_gap = high_sales - low_sales
        demand_ratio = high_sales / low_sales

        transfers.append(
            {
                "high_demand_store": f"STORE_{random.randint(1, N_STORES):03d}",
                "high_demand_name": f"{location} SuperStore {random.randint(1, 5)}",
                "low_demand_store": f"STORE_{random.randint(1, N_STORES):03d}",
                "low_demand_name": f"{location} Express {random.randint(1, 5)}",
                "location": location,
                "product_sku": f"PRD_{random.randint(1, N_PRODUCTS):03d}",
                "product_name": product_name,
                "s1_sales": high_sales,
                "s2_sales": low_sales,
                "sales_gap": sales_gap,
                "demand_ratio": demand_ratio,
            }
        )

    df = pd.DataFrame(transfers)
    df = df.sort_values("sales_gap", ascending=False).reset_index(drop=True)

    return df


def generate_mock_location_summary():
    """Generate mock location inventory summary"""
    countries_cities = {
        "USA": [
            "New York",
            "Los Angeles",
            "Chicago",
            "Houston",
            "Phoenix",
            "Philadelphia",
        ],
        "UK": ["London", "Manchester", "Birmingham", "Liverpool"],
        "Germany": ["Berlin", "Munich", "Hamburg", "Cologne"],
        "France": ["Paris", "Lyon", "Marseille", "Toulouse"],
    }

    locations = []
    for country, cities in countries_cities.items():
        for city in cities:
            store_count = random.randint(3, 12)
            product_variety = random.randint(50, 200)
            total_sales = random.uniform(50000, 500000)
            avg_sales = total_sales / (store_count * product_variety)

            locations.append(
                {
                    "country": country,
                    "city": city,
                    "store_count": store_count,
                    "product_variety": product_variety,
                    "total_sales": total_sales,
                    "avg_sales_per_relationship": avg_sales,
                }
            )

    df = pd.DataFrame(locations)
    df = df.sort_values("total_sales", ascending=False).reset_index(drop=True)

    return df


def generate_mock_analytics():
    """Generate all mock analytics data"""
    print("🎭 Generating mock Neo4j analytics data for testing...")

    output_dir = Path("data/4_analytics/neo4j_core")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate datasets
    print("📊 Generating cross-selling data...")
    cross_sell_df = generate_mock_cross_sell_data()
    cross_sell_df.to_csv(output_dir / "cross_sell_recommendations.csv", index=False)

    print("🏪 Generating store similarity data...")
    similarity_df = generate_mock_store_similarity_data()
    similarity_df.to_csv(output_dir / "store_similarity_clusters.csv", index=False)

    print("📦 Generating inventory transfer data...")
    transfer_df = generate_mock_inventory_transfer_data()
    transfer_df.to_csv(output_dir / "inventory_transfer_opportunities.csv", index=False)

    print("🌍 Generating location summary data...")
    location_df = generate_mock_location_summary()
    location_df.to_csv(output_dir / "location_inventory_summary.csv", index=False)

    print("\n✅ Mock analytics data generated!")
    print(f"📁 Saved to: {output_dir}")
    print("\n📊 Generated datasets:")
    print(f"  • Cross-selling pairs: {len(cross_sell_df)}")
    print(f"  • Store similarity pairs: {len(similarity_df)}")
    print(f"  • Transfer opportunities: {len(transfer_df)}")
    print(f"  • Location summaries: {len(location_df)}")

    return {
        "cross_sell": cross_sell_df,
        "similarity": similarity_df,
        "transfers": transfer_df,
        "locations": location_df,
        "output_dir": output_dir,
    }


if __name__ == "__main__":
    generate_mock_analytics()
