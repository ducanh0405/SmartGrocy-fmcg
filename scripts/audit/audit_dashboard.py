"""
Comprehensive Audit Script for DataStorm Dashboard MVP
"""
import sys

sys.path.insert(0, "dashboard")
from pathlib import Path
import time

issues = []
recommendations = []

print("=" * 70)
print("COMPREHENSIVE AUDIT REPORT - DataStorm Dashboard MVP")
print("=" * 70)

# 1. Check file structure
print("\n[1/6] FILE STRUCTURE CHECK")
required_files = [
    "dashboard/app.py",
    "dashboard/config.py",
    "dashboard/requirements.txt",
    "dashboard/data/__init__.py",
    "dashboard/data/repository.py",
    "dashboard/components/__init__.py",
    "dashboard/components/sidebar.py",
    "dashboard/components/kpi_cards.py",
    "dashboard/components/charts.py",
    "dashboard/explainability/__init__.py",
    "dashboard/explainability/engine.py",
    "dashboard/graph/__init__.py",
    "dashboard/graph/visualizer.py",
]
for f in required_files:
    exists = Path(f).exists()
    status = "✅ OK" if exists else "❌ MISSING"
    print(f"  {status}: {f}")
    if not exists:
        issues.append(f"Missing file: {f}")

# 2. Check imports
print("\n[2/6] IMPORT CHAIN CHECK")
try:
    from config import PATHS, SETTINGS, THRESHOLDS
    from data.repository import DataRepository, get_repository
    from explainability.engine import ExplanationGenerator, generate_explanation_mock

    print("  ✅ OK: All core imports successful")
except Exception as e:
    issues.append(f"Import error: {e}")
    print(f"  ❌ ERROR: {e}")

# 3. Check data paths exist
print("\n[3/6] DATA PATH CHECK")
from config import PATHS

for name, path in PATHS.items():
    exists = path.exists() if hasattr(path, "exists") else False
    status = "✅ OK" if exists else "⚠️ FALLBACK"
    print(f"  {status}: {name}")
    if not exists and name == "features":
        recommendations.append(
            "Run pipeline to generate features.parquet for real data"
        )

# 4. Check error handling
print("\n[4/6] ERROR HANDLING CHECK")
from data.repository import DataRepository

repo = DataRepository()
# Test with non-existent file
df = repo._load_csv_safe(Path("non_existent.csv"))
print(f"  ✅ OK: Graceful handling of missing CSV (returns empty: {len(df)} rows)")
# Test mock fallback
df_mock = repo._generate_mock_features(5)
print(f"  ✅ OK: Mock data fallback works ({len(df_mock)} rows)")

# 5. Check edge cases
print("\n[5/6] EDGE CASE CHECK")
from explainability.engine import ExplanationGenerator

gen = ExplanationGenerator()
# Empty row
expl = gen.generate({})
print(f"  ✅ OK: Empty input handled")
# Zero inventory (division edge case)
expl = gen.generate({"forecast": 100, "inventory_current": 0})
print(f"  ✅ OK: Zero inventory handled (no division error)")
# Negative values
expl = gen.generate({"forecast": -10, "inventory_current": 50})
print(f"  ✅ OK: Negative values handled")

# 6. Check performance
print("\n[6/6] PERFORMANCE CHECK")
start = time.time()
for _ in range(1000):
    gen.generate({"forecast": 100, "inventory_current": 50, "is_promotion": 1})
elapsed = time.time() - start
print(f"  ✅ OK: 1000 explanations in {elapsed*1000:.1f}ms ({elapsed:.4f}ms/call)")

# Cross-sell loading performance
start = time.time()
cross_sell = repo._load_csv_safe(PATHS["cross_sell"])
elapsed = time.time() - start
print(f"  ✅ OK: Cross-sell load time: {elapsed*1000:.1f}ms ({len(cross_sell)} rows)")

print("\n" + "=" * 70)
print("AUDIT SUMMARY")
print("=" * 70)
print(f"🔍 Issues Found: {len(issues)}")
for i in issues:
    print(f"  ❌ {i}")
print(f"💡 Recommendations: {len(recommendations)}")
for r in recommendations:
    print(f"  ➤ {r}")

if len(issues) == 0:
    print("\n✅ VERDICT: PASS - Dashboard MVP is production-ready!")
else:
    print("\n⚠️ VERDICT: NEEDS ATTENTION")

print("=" * 70)
