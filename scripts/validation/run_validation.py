#!/usr/bin/env python3
"""
Run comprehensive data validation
"""

import sys
import os

# Add src directory to path
sys.path.insert(0, 'src')

from data_validation.comprehensive_data_evaluation import DataQualityEvaluator

def main():
    print("🔍 RUNNING COMPREHENSIVE DATA VALIDATION")
    print("=" * 60)

    try:
        # Initialize evaluator
        evaluator = DataQualityEvaluator()
        print("✅ Evaluator initialized successfully")

        # Run all tests
        print("🚀 Running validation tests...")
        results = evaluator.run_all_tests()

        # Print results
        print("\n📊 VALIDATION RESULTS:")
        print(f"Overall Score: {results['overall_score']:.1f}%")
        print(f"Passed Tests: {results['passed_tests']}/{results['total_tests']}")
        print(f"Failed Tests: {len(results.get('failed_tests', []))}")

        if results.get('failed_tests'):
            print("\n❌ FAILED TESTS:")
            for test in results['failed_tests'][:10]:  # Show first 10
                print(f"  - {test}")

        if results.get('passed_tests'):
            print("\n✅ PASSED TESTS:")
            for test in results['passed_tests'][:10]:  # Show first 10
                print(f"  + {test}")
            if len(results['passed_tests']) > 10:
                print(f"  ... and {len(results['passed_tests']) - 10} more")

        # Detailed test results
        if 'test_results' in results:
            print("\n🔍 CRITICAL TEST RESULTS:")
            critical_tests = ['performance_regression', 'feature_calculations', 'data_completeness']
            for test_name in critical_tests:
                if test_name in results['test_results']:
                    test_result = results['test_results'][test_name]
                    status = "✅ PASS" if test_result.get('status') == 'pass' else "❌ FAIL"
                    message = test_result.get('message', test_result.get('status', 'Unknown'))
                    print(f"  {test_name}: {status}")
                    if status == "❌ FAIL":
                        print(f"    Message: {message}")

    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 60)
    print("VALIDATION COMPLETE")

if __name__ == "__main__":
    main()