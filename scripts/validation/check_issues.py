import json

import pandas as pd

print("=" * 80)
print("REMAINING ISSUES CHECK")
print("=" * 80)

# 1. Check Z-class items
print("\n1. XYZ VOLATILITY - Z-class items:")
df = pd.read_csv("data/5_business/abc_xyz_matrix.csv")
z_items = df[df["xyz_class"] == "Z"]
print(f"   Z-class count: {len(z_items)} (Expected: 5-10)")
print(f"   Status: {'⚠️ ISSUE - No volatile items' if len(z_items) == 0 else '✅ OK'}")

# 2. Check weather sensitivity
print("\n2. WEATHER SENSITIVITY:")
with open("data/5_business/advanced_analytics_results.json", encoding="utf-8") as f:
    data = json.load(f)

cats = data["weather_impact"]["by_category"]
sensitive_cats = [
    cat
    for cat, info in cats.items()
    if info["temp_sensitivity"] != "None" or info["rain_sensitivity"] != "None"
]

print(f"   Categories with weather sensitivity: {len(sensitive_cats)}/{len(cats)}")
for cat in sensitive_cats[:3]:
    info = cats[cat]
    print(
        f"   - {cat}: Temp={info['temp_sensitivity']}, Rain={info['rain_sensitivity']}"
    )

if len(sensitive_cats) == 0:
    print("   Status: ⚠️ ISSUE - No weather-sensitive categories detected")
else:
    print(f"   Status: ✅ OK - {len(sensitive_cats)} categories show sensitivity")

# 3. Check geographic clustering
print("\n3. GEOGRAPHIC CLUSTERING:")
regional = data["geographic_clustering"]["regional_demand"]
high_demand = [r for r in regional if r.get("region_type") == "High Demand"]
low_demand = [r for r in regional if r.get("region_type") == "Low Demand"]

print(f"   High demand regions: {len(high_demand)}")
print(f"   Low demand regions: {len(low_demand)}")
print(
    f"   Status: {'⚠️ ISSUE - No differentiation' if len(high_demand) == 0 and len(low_demand) == 0 else '✅ OK'}"
)

# 4. Check channel margins
print("\n4. CHANNEL MARGINS:")
margins = {
    ch: m.get("avg_margin_pct", 0)
    for ch, m in data["channel_analytics"]["metrics"].items()
}
print(f"   Margin range: {min(margins.values()):.1f}% - {max(margins.values()):.1f}%")
all_same = len(set(margins.values())) == 1
print(
    f"   Status: {'⚠️ ISSUE - All margins identical' if all_same else '✅ OK - Margins vary by channel'}"
)

# Summary
print("\n" + "=" * 80)
print("SUMMARY:")
print("=" * 80)
issues = []
if len(z_items) == 0:
    issues.append("No Z-class (volatile) items")
if len(sensitive_cats) == 0:
    issues.append("No weather-sensitive categories")
if len(high_demand) == 0 and len(low_demand) == 0:
    issues.append("No geographic demand differentiation")
if all_same:
    issues.append("All channel margins identical")

if issues:
    print(f"\n⚠️ {len(issues)} ISSUES FOUND:")
    for i, issue in enumerate(issues, 1):
        print(f"   {i}. {issue}")
else:
    print("\n✅ NO CRITICAL ISSUES - All modules working as expected!")
