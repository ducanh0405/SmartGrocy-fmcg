"""
COMPREHENSIVE PROJECT AUDIT SCRIPT
===================================
Deep analysis of DataStorm FMCG Forecasting Project

Checks:
1. File Structure & Organization
2. Missing Dependencies
3. Code Quality Issues
4. Data Pipeline Integrity
5. Configuration Consistency
6. Security Vulnerabilities
7. Performance Bottlenecks
8. Documentation Gaps
"""
import os
import sys
import re
import ast
import json
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Tuple, Any

# Configuration
PROJECT_ROOT = Path(__file__).parent
SRC_ROOT = PROJECT_ROOT / "src"

issues = []
warnings = []
recommendations = []


def add_issue(category: str, severity: str, description: str, solution: str):
    issues.append(
        {
            "category": category,
            "severity": severity,
            "description": description,
            "solution": solution,
        }
    )


def add_warning(category: str, description: str, recommendation: str):
    warnings.append(
        {
            "category": category,
            "description": description,
            "recommendation": recommendation,
        }
    )


def add_recommendation(category: str, description: str, benefit: str):
    recommendations.append(
        {"category": category, "description": description, "benefit": benefit}
    )


# ============================================================================
# 1. FILE STRUCTURE ANALYSIS
# ============================================================================
def check_file_structure():
    print("\n[1/8] FILE STRUCTURE ANALYSIS")

    # Required directories
    required_dirs = {
        "src": "Core source code",
        "src/1_data_ingestion": "Data ingestion module",
        "src/2_data_processing": "Data processing module",
        "src/3_feature_enrichment": "Feature engineering module",
        "src/4_data_validation": "Data validation module",
        "src/5_model": "ML models module",
        "src/core": "Core utilities",
        "configs": "Configuration files",
        "data": "Data directory",
        "dashboard": "Dashboard application",
    }

    for dir_path, description in required_dirs.items():
        full_path = PROJECT_ROOT / dir_path
        if full_path.exists():
            print(f"  ✅ {dir_path}")
        else:
            print(f"  ❌ MISSING: {dir_path} ({description})")
            add_issue(
                "Structure",
                "HIGH",
                f"Missing directory: {dir_path}",
                f"Create directory: mkdir {dir_path}",
            )

    # Check for expected data directories
    data_subdirs = ["0_raw", "1_parquet", "2_cleaned", "3_features"]
    for subdir in data_subdirs:
        path = PROJECT_ROOT / "data" / subdir
        if not path.exists():
            add_warning(
                "Data",
                f"Data directory missing: data/{subdir}",
                "Run pipeline to generate data files",
            )
            print(f"  ⚠️ data/{subdir} (will be created by pipeline)")


# ============================================================================
# 2. DEPENDENCY ANALYSIS
# ============================================================================
def check_dependencies():
    print("\n[2/8] DEPENDENCY ANALYSIS")

    req_file = PROJECT_ROOT / "requirements.txt"
    if not req_file.exists():
        add_issue(
            "Dependencies",
            "CRITICAL",
            "requirements.txt not found",
            "Create requirements.txt with all dependencies",
        )
        return

    with open(req_file, "r") as f:
        requirements = f.read()

    # Check for version conflicts
    deps = {}
    for line in requirements.split("\n"):
        line = line.strip()
        if line and not line.startswith("#"):
            match = re.match(r"([a-zA-Z0-9\-_]+)([><=]+)?(.+)?", line)
            if match:
                pkg = match.group(1)
                deps[pkg] = line

    print(f"  ✅ Found {len(deps)} dependencies")

    # Check for potentially problematic versions
    problem_deps = {
        "pyarrow": ">=22.0.0 may not be compatible with all pandas versions",
        "polars": "Consider if both pandas and polars are needed",
    }

    for dep, note in problem_deps.items():
        if dep in deps:
            add_warning(
                "Dependencies", f"{dep}: {note}", "Review dependency compatibility"
            )

    # Check for missing common dependencies
    common_missing = []
    recommended_deps = ["pytest", "black", "flake8", "mypy", "pre-commit"]
    for dep in recommended_deps:
        if dep.lower() not in [d.lower() for d in deps.keys()]:
            common_missing.append(dep)

    if common_missing:
        add_recommendation(
            "Dependencies",
            f"Missing dev dependencies: {', '.join(common_missing)}",
            "Better code quality and testing",
        )


# ============================================================================
# 3. CODE QUALITY ANALYSIS
# ============================================================================
def check_code_quality():
    print("\n[3/8] CODE QUALITY ANALYSIS")

    python_files = list(PROJECT_ROOT.rglob("*.py"))
    python_files = [
        f for f in python_files if ".venv" not in str(f) and ".git" not in str(f)
    ]

    print(f"  📊 Analyzing {len(python_files)} Python files...")

    total_lines = 0
    large_files = []
    files_without_docstrings = []
    files_with_todos = []
    hardcoded_paths = []

    for py_file in python_files:
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            lines = content.count("\n")
            total_lines += lines

            # Check for large files
            if lines > 500:
                large_files.append((py_file.relative_to(PROJECT_ROOT), lines))

            # Check for missing docstrings
            if not content.strip().startswith('"""') and not content.strip().startswith(
                "'''"
            ):
                if lines > 50:  # Only for non-trivial files
                    files_without_docstrings.append(
                        str(py_file.relative_to(PROJECT_ROOT))
                    )

            # Check for TODOs/FIXMEs
            if "TODO" in content or "FIXME" in content:
                count = content.count("TODO") + content.count("FIXME")
                files_with_todos.append((str(py_file.relative_to(PROJECT_ROOT)), count))

            # Check for hardcoded paths
            if re.search(r'["\'][A-Z]:\\', content) or re.search(
                r'["\']/home/', content
            ):
                hardcoded_paths.append(str(py_file.relative_to(PROJECT_ROOT)))

        except Exception as e:
            pass

    print(f"  ✅ Total: {total_lines:,} lines of code")

    if large_files:
        print(f"  ⚠️ Large files (>500 lines):")
        for f, lines in sorted(large_files, key=lambda x: -x[1])[:5]:
            print(f"      - {f}: {lines} lines")
            if lines > 1000:
                add_warning(
                    "Code Quality",
                    f"Very large file: {f} ({lines} lines)",
                    "Consider splitting into smaller modules",
                )

    if files_with_todos:
        total_todos = sum(c for _, c in files_with_todos)
        print(f"  ⚠️ {total_todos} TODO/FIXME comments in {len(files_with_todos)} files")
        add_recommendation(
            "Code Quality",
            f"{total_todos} TODO/FIXME items pending",
            "Clean up technical debt",
        )

    if hardcoded_paths:
        print(f"  ❌ {len(hardcoded_paths)} files with hardcoded paths")
        add_issue(
            "Code Quality",
            "MEDIUM",
            f"Hardcoded paths found in {len(hardcoded_paths)} files",
            "Use Path objects and config for all paths",
        )


# ============================================================================
# 4. DATA PIPELINE INTEGRITY
# ============================================================================
def check_pipeline_integrity():
    print("\n[4/8] DATA PIPELINE INTEGRITY")

    pipeline_file = PROJECT_ROOT / "pipeline.py"
    if not pipeline_file.exists():
        add_issue(
            "Pipeline", "CRITICAL", "pipeline.py not found", "Create main pipeline file"
        )
        return

    content = pipeline_file.read_text(encoding="utf-8", errors="ignore")

    # Check for all pipeline stages
    stages = [
        ("run_data_ingestion", "Data Ingestion"),
        ("run_data_processing", "Data Processing"),
        ("run_feature_engineering", "Feature Engineering"),
        ("run_memory_optimization", "Memory Optimization"),
        ("run_neo4j_loading", "Neo4j Loading"),
        ("run_data_validation", "Data Validation"),
        ("run_model_training", "Model Training"),
    ]

    missing_stages = []
    for func, name in stages:
        if f"def {func}" in content:
            print(f"  ✅ {name}")
        else:
            print(f"  ❌ MISSING: {name}")
            missing_stages.append(name)

    if missing_stages:
        add_issue(
            "Pipeline",
            "HIGH",
            f"Missing pipeline stages: {', '.join(missing_stages)}",
            "Implement missing pipeline functions",
        )

    # Check for error handling
    try_except_count = content.count("try:")
    if try_except_count < 10:
        add_warning(
            "Pipeline",
            f"Limited error handling ({try_except_count} try blocks in 1800+ lines)",
            "Add more comprehensive error handling",
        )


# ============================================================================
# 5. CONFIGURATION CONSISTENCY
# ============================================================================
def check_configuration():
    print("\n[5/8] CONFIGURATION CONSISTENCY")

    config_files = list((PROJECT_ROOT / "configs").glob("*.yaml")) + list(
        (PROJECT_ROOT / "configs").glob("*.yml")
    )

    print(f"  📊 Found {len(config_files)} config files")

    configs_checked = 0
    for config_file in config_files:
        try:
            import yaml

            with open(config_file, "r") as f:
                config = yaml.safe_load(f)
            configs_checked += 1

            # Check for required sections
            required_sections = ["data_paths", "database", "pipeline"]
            for section in required_sections:
                if section not in config:
                    add_warning(
                        "Configuration",
                        f"{config_file.name} missing section: {section}",
                        "Add required configuration section",
                    )
        except Exception as e:
            add_issue(
                "Configuration",
                "MEDIUM",
                f"Invalid YAML in {config_file.name}: {str(e)[:50]}",
                "Fix YAML syntax errors",
            )

    print(f"  ✅ {configs_checked} configs validated")


# ============================================================================
# 6. SECURITY CHECK
# ============================================================================
def check_security():
    print("\n[6/8] SECURITY ANALYSIS")

    security_issues = []

    # Check for hardcoded credentials
    sensitive_patterns = [
        (r'password\s*=\s*["\'][^"\']+["\']', "Hardcoded password"),
        (r'api_key\s*=\s*["\'][^"\']+["\']', "Hardcoded API key"),
        (r'secret\s*=\s*["\'][^"\']+["\']', "Hardcoded secret"),
    ]

    python_files = list(PROJECT_ROOT.rglob("*.py"))
    python_files = [f for f in python_files if ".venv" not in str(f)]

    for py_file in python_files:
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            for pattern, desc in sensitive_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    # Skip if it's a config loader or environment variable
                    if "os.environ" not in content[:500]:
                        security_issues.append(
                            (str(py_file.relative_to(PROJECT_ROOT)), desc)
                        )
        except:
            pass

    # Check .env and .gitignore
    gitignore = PROJECT_ROOT / ".gitignore"
    if gitignore.exists():
        gitignore_content = gitignore.read_text()
        if ".env" not in gitignore_content:
            add_warning("Security", ".env not in .gitignore", "Add .env to .gitignore")

    if security_issues:
        print(f"  ⚠️ Found {len(security_issues)} potential security issues")
        for file, desc in security_issues[:3]:
            add_warning("Security", f"{desc} in {file}", "Use environment variables")
    else:
        print("  ✅ No obvious security issues found")


# ============================================================================
# 7. PERFORMANCE ANALYSIS
# ============================================================================
def check_performance():
    print("\n[7/8] PERFORMANCE ANALYSIS")

    perf_issues = []

    python_files = list(SRC_ROOT.rglob("*.py"))

    for py_file in python_files:
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")

            # Check for inefficient patterns
            if ".iterrows()" in content:
                perf_issues.append(
                    (
                        str(py_file.relative_to(PROJECT_ROOT)),
                        "Using iterrows() - slow for large DataFrames",
                    )
                )

            if "for index, row in" in content and "df" in content:
                perf_issues.append(
                    (
                        str(py_file.relative_to(PROJECT_ROOT)),
                        "Iteration over DataFrame rows - use vectorized ops",
                    )
                )

            if ".apply(" in content and "axis=1" in content:
                # This is sometimes necessary but often slow
                count = content.count(".apply(")
                if count > 3:
                    perf_issues.append(
                        (
                            str(py_file.relative_to(PROJECT_ROOT)),
                            f"Multiple row-wise apply() calls ({count}) - consider vectorization",
                        )
                    )
        except:
            pass

    if perf_issues:
        print(f"  ⚠️ Found {len(perf_issues)} potential performance issues")
        for file, issue in perf_issues[:5]:
            print(f"      - {file}: {issue[:50]}...")
            add_warning("Performance", f"{file}: {issue}", "Use vectorized operations")
    else:
        print("  ✅ No obvious performance issues found")


# ============================================================================
# 8. DOCUMENTATION CHECK
# ============================================================================
def check_documentation():
    print("\n[8/8] DOCUMENTATION ANALYSIS")

    # Check for required docs
    required_docs = {
        "README.md": "Project overview",
        "CONTRIBUTING.md": "Contribution guidelines",
        "requirements.txt": "Dependencies",
    }

    for doc, desc in required_docs.items():
        if (PROJECT_ROOT / doc).exists():
            print(f"  ✅ {doc}")
        else:
            print(f"  ❌ MISSING: {doc}")
            add_issue(
                "Documentation",
                "MEDIUM",
                f"Missing {doc} ({desc})",
                f"Create {doc} file",
            )

    # Check README quality
    readme = PROJECT_ROOT / "README.md"
    if readme.exists():
        content = readme.read_text()
        sections = ["Installation", "Usage", "API", "Contributing"]
        missing_sections = [s for s in sections if s.lower() not in content.lower()]
        if missing_sections:
            add_recommendation(
                "Documentation",
                f"README missing sections: {', '.join(missing_sections)}",
                "More comprehensive documentation",
            )


# ============================================================================
# MAIN EXECUTION
# ============================================================================
def main():
    print("=" * 70)
    print("DATASTORM PROJECT - COMPREHENSIVE AUDIT REPORT")
    print("=" * 70)
    print(f"Project Root: {PROJECT_ROOT}")
    print(f"Timestamp: {__import__('datetime').datetime.now().isoformat()}")

    # Run all checks
    check_file_structure()
    check_dependencies()
    check_code_quality()
    check_pipeline_integrity()
    check_configuration()
    check_security()
    check_performance()
    check_documentation()

    # Summary
    print("\n" + "=" * 70)
    print("AUDIT SUMMARY")
    print("=" * 70)

    critical_issues = [i for i in issues if i["severity"] == "CRITICAL"]
    high_issues = [i for i in issues if i["severity"] == "HIGH"]
    medium_issues = [i for i in issues if i["severity"] == "MEDIUM"]

    print(f"\n🔴 CRITICAL Issues: {len(critical_issues)}")
    for issue in critical_issues:
        print(f"   [{issue['category']}] {issue['description']}")
        print(f"   → Solution: {issue['solution']}")

    print(f"\n🟠 HIGH Issues: {len(high_issues)}")
    for issue in high_issues:
        print(f"   [{issue['category']}] {issue['description']}")
        print(f"   → Solution: {issue['solution']}")

    print(f"\n🟡 MEDIUM Issues: {len(medium_issues)}")
    for issue in medium_issues[:5]:
        print(f"   [{issue['category']}] {issue['description']}")

    print(f"\n⚠️ Warnings: {len(warnings)}")
    for w in warnings[:5]:
        print(f"   [{w['category']}] {w['description']}")

    print(f"\n💡 Recommendations: {len(recommendations)}")
    for r in recommendations:
        print(f"   [{r['category']}] {r['description']}")
        print(f"   → Benefit: {r['benefit']}")

    print("\n" + "=" * 70)
    total_issues = len(issues)
    if total_issues == 0:
        print("✅ VERDICT: PROJECT IS PRODUCTION-READY")
    elif len(critical_issues) > 0:
        print("🔴 VERDICT: CRITICAL ISSUES NEED IMMEDIATE ATTENTION")
    elif len(high_issues) > 2:
        print("🟠 VERDICT: HIGH PRIORITY ISSUES FOUND")
    else:
        print("🟡 VERDICT: MINOR IMPROVEMENTS RECOMMENDED")
    print("=" * 70)

    return issues, warnings, recommendations


if __name__ == "__main__":
    main()
