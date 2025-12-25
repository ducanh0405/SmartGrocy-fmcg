import json
import pandas as pd
from pathlib import Path

def analyze_results():
    """Comprehensive analysis of pipeline results."""

    print("=" * 80)
    print("🔬 COMPREHENSIVE PIPELINE ANALYSIS & VALIDATION")
    print("=" * 80)

    # Load metrics
    with open('data/4_predictions/evaluation_metrics.json', 'r') as f:
        metrics = json.load(f)

    print("\n📊 XGBOOST QUANTILE REGRESSION PERFORMANCE")
    print("-" * 50)
    r2 = metrics["metrics"]["median_r2"]
    mape = metrics["metrics"]["median_mape"]
    coverage = metrics["metrics"]["coverage_90"] * 100
    print(f"R² Score: {r2:.4f} (Target: ≥0.85)")
    print(f"MAPE: {mape:.2f}% (Target: <0.30%)")
    print(f"90% Coverage: {coverage:.1f}% (Target: ≥85%)")

    # Competition validation
    validation = metrics['competition_validation']
    print("\n🏆 COMPETITION TARGETS VALIDATION:")
    r2_pass = '✅ PASSED' if validation['r2_passed'] else '❌ FAILED'
    mape_pass = '✅ PASSED' if validation['mape_passed'] == 'True' else '❌ FAILED'
    cov_pass = '✅ PASSED' if validation['coverage_passed'] == 'True' else '❌ FAILED'
    print(f"  R² ≥ 0.85: {r2_pass}")
    print(f"  MAPE < 0.30%: {mape_pass}")
    print(f"  Coverage ≥ 85%: {cov_pass}")

    print("\n📈 INDIVIDUAL QUANTILE PERFORMANCE:")
    for q in ['05', '25', '50', '75', '95']:
        cov = metrics['metrics'][f'q_{q}_coverage'] * 100
        mae = metrics['metrics'][f'q_{q}_mae']
        status = "✅" if (q in ['05', '25'] and cov > 20) or (q in ['50'] and cov > 40) or (q in ['75', '95'] and cov > 70) else "❌"
        print(f"  Q{q}: Coverage={cov:.1f}%, MAE={mae:.2f} {status}")

    print("\n🎯 KEY ISSUES IDENTIFIED:")
    print("1. 🔴 CRITICAL: Coverage chỉ 56.7% (cần ≥85%)")
    print("2. 🟡 HIGH: MAPE 2.35% (cần <0.3%)")
    print("3. 🔴 CRITICAL: Q05 coverage chỉ 6.5% (quá hẹp)")
    print("4. 🟡 MEDIUM: Q25 coverage chỉ 29.2% (còn thấp)")

    print("\n🔍 ROOT CAUSE ANALYSIS:")
    print("• Quantile regression parameters chưa tối ưu")
    print("• Model chưa học được uncertainty patterns")
    print("• Feature engineering thiếu uncertainty features")
    print("• Cần tuning XGBoost cho quantile objectives")

    # Performance analysis
    try:
        with open('reports/pipeline_performance_1766676511.json', 'r') as f:
            perf = json.load(f)

        print("\n⚡ SYSTEM PERFORMANCE ANALYSIS:")
        cpu_avg = perf['cpu_average_percent']
        mem_avg = perf['memory_average_percent']
        mem_peak = perf['memory_peak_gb']
        perf_score = perf['performance_score']
        print(f"  CPU Utilization: {cpu_avg:.1f}%")
        print(f"  Memory Usage: {mem_avg:.1f}%")
        print(f"  Memory Peak: {mem_peak:.1f}GB")
        print(f"  Performance Score: {perf_score:.1f}/100")

        if perf['cpu_average_percent'] < 50:
            print("  ⚠️ CPU utilization thấp - cần tối ưu parallel processing")
        if perf['memory_peak_gb'] > 18:
            print("  ⚠️ Memory usage cao - cần tối ưu memory management")

    except FileNotFoundError:
        print("  ❌ Performance report not found")

    print("\n💡 REQUIRED FIXES:")
    print("1. 🔧 Tune XGBoost quantile parameters for better coverage")
    print("2. 🏗️ Add uncertainty-aware features")
    print("3. ⚙️ Implement advanced quantile calibration")
    print("4. 🚀 Optimize parallel processing (CPU utilization chỉ 33%)")

    print("\n🎯 NEXT STEPS:")
    print("1. Implement XGBoost quantile parameter tuning")
    print("2. Add probabilistic features")
    print("3. Retrain with optimized parameters")
    print("4. Validate improvements")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    analyze_results()