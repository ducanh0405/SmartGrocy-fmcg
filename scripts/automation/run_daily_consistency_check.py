#!/usr/bin/env python3
"""
Daily Data Consistency Check Automation Script

This script runs automated data consistency checks and can be scheduled
via cron jobs (Linux/Mac) or Task Scheduler (Windows).

Usage:
    python run_daily_consistency_check.py

For scheduling:
- Linux/Mac: Add to crontab -e
    0 6 * * * cd /path/to/project && python scripts/automation/run_daily_consistency_check.py

- Windows: Task Scheduler
    - Create new task
    - Trigger: Daily at 6:00 AM
    - Action: Start a program
    - Program: python.exe
    - Arguments: scripts/automation/run_daily_consistency_check.py
    - Start in: D:\datastorm\smartgrocy

Author: Senior Data Quality Engineer
"""

import json
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import the consistency checker directly
sys.path.insert(0, str(project_root / "src" / "3_data_validation"))
from consistency_checker import run_consistency_check


def setup_logging():
    """Setup logging for automated checks"""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    logging.basicConfig(
        filename=log_dir / "daily_consistency_check.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Also log to console
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    console.setFormatter(formatter)
    logging.getLogger("").addHandler(console)

    return logging.getLogger(__name__)


def load_config():
    """Load configuration for automated checks"""
    config_file = Path("config/automated_checks_config.json")

    default_config = {
        "data_paths": [
            "data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet",
            "data/2_cleaned/fmcg_sales_cleaned.parquet",
        ],
        "alert_thresholds": {"critical_issues": 1, "warning_issues": 10},
        "email_alerts": {"enabled": False, "recipients": []},
    }

    if config_file.exists():
        try:
            with open(config_file, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load config file: {e}")

    return default_config


def check_alert_conditions(results, config):
    """Check if alerts should be triggered"""
    alerts = []

    # Extract metrics
    business_logic = results.get("summary", {}).get("business_logic", {})
    critical_issues = business_logic.get("critical_issues", 0)
    warning_issues = business_logic.get("warning_issues", 0)

    # Critical alert
    if critical_issues >= config["alert_thresholds"]["critical_issues"]:
        alerts.append(
            {
                "level": "CRITICAL",
                "message": f"{critical_issues} loss-making sales detected",
                "details": {
                    "critical_count": critical_issues,
                    "affected_stores": results.get("summary", {})
                    .get("business_logic", {})
                    .get("loss_making_sales_details", {})
                    .get("affected_stores", 0),
                    "affected_products": results.get("summary", {})
                    .get("business_logic", {})
                    .get("loss_making_sales_details", {})
                    .get("affected_products", 0),
                },
            }
        )

    # Warning alert
    if warning_issues >= config["alert_thresholds"]["warning_issues"]:
        alerts.append(
            {
                "level": "WARNING",
                "message": f"{warning_issues} high margin sales detected",
                "details": {
                    "warning_count": warning_issues,
                    "max_margin": business_logic.get(
                        "high_margin_sales_details", {}
                    ).get("max_margin", 0),
                },
            }
        )

    return alerts


def send_alerts(alerts, config, logger):
    """Send alerts (placeholder for email implementation)"""
    if not config.get("email_alerts", {}).get("enabled", False):
        logger.info("Email alerts disabled, logging alerts only")
        for alert in alerts:
            logger.warning(f"ALERT {alert['level']}: {alert['message']}")
        return

    # TODO: Implement actual email sending
    logger.info(f"Would send {len(alerts)} alerts via email")


def generate_summary_report(results, alerts, config):
    """Generate a summary report for the day"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    summary = f"""
================================================================================
DAILY DATA CONSISTENCY CHECK SUMMARY
================================================================================
Timestamp: {timestamp}
Status: {"❌ ISSUES DETECTED" if results.get("overall_status") == "failed" else "✅ ALL GOOD"}

🔍 OVERVIEW:
   Files Checked: {len(config["data_paths"])}
   Overall Status: {results.get("overall_status", "unknown").upper()}
   Total Issues: {results.get("total_issues", 0)}
   Failed Checks: {results.get("failed_checks", 0)}/3

🔍 BUSINESS LOGIC METRICS:
   Loss-Making Sales: {results.get("summary", {}).get("business_logic", {}).get("critical_issues", 0)}
   High Margin Sales: {results.get("summary", {}).get("business_logic", {}).get("warning_issues", 0)}
   Calculation Errors: {results.get("summary", {}).get("business_logic", {}).get("gross_sales_errors", 0) + results.get("summary", {}).get("business_logic", {}).get("net_sales_errors", 0)}

⚠️ ALERTS TRIGGERED: {len(alerts)}
"""

    for i, alert in enumerate(alerts, 1):
        summary += f"\n   {i}. {alert['level']}: {alert['message']}"

    summary += """

📊 TREND ANALYSIS:
   (Compare with historical data in reports/consistency_history.json)

================================================================================
"""

    return summary


def main():
    """Main function for daily consistency check"""
    logger = setup_logging()
    logger.info("Starting daily data consistency check")

    try:
        # Load configuration
        config = load_config()
        logger.info(f"Loaded configuration for {len(config['data_paths'])} data files")

        # Track results
        all_results = {}
        all_alerts = []

        # Check each data file
        for data_path in config["data_paths"]:
            data_path_obj = Path(data_path)

            if not data_path_obj.exists():
                logger.warning(f"Data file not found: {data_path}")
                continue

            logger.info(f"Checking consistency for: {data_path}")

            try:
                results, report = run_consistency_check(data_path_obj)

                # Save individual report
                report_filename = f"daily_consistency_{data_path_obj.stem}_{datetime.now().strftime('%Y%m%d')}.txt"
                report_path = Path("reports") / report_filename
                report_path.parent.mkdir(exist_ok=True)

                with open(report_path, "w", encoding="utf-8") as f:
                    f.write(report)

                logger.info(f"Individual report saved: {report_path}")
                all_results[data_path] = results

                # Check for alerts
                alerts = check_alert_conditions(results, config)
                all_alerts.extend(alerts)

            except Exception as e:
                logger.error(f"Error checking {data_path}: {str(e)}")
                all_results[data_path] = {"error": str(e)}

        # Aggregate results (simplified - take the worst status)
        overall_status = "passed"
        total_issues = 0
        total_failed_checks = 0
        total_critical_issues = 0
        total_warning_issues = 0

        for path, result in all_results.items():
            if result.get("overall_status") == "failed":
                overall_status = "failed"
            total_issues += result.get("total_issues", 0)
            total_failed_checks += result.get("failed_checks", 0)
            total_critical_issues += (
                result.get("summary", {})
                .get("business_logic", {})
                .get("critical_issues", 0)
            )
            total_warning_issues += (
                result.get("summary", {})
                .get("business_logic", {})
                .get("warning_issues", 0)
            )

        aggregated_results = {
            "overall_status": overall_status,
            "total_issues": total_issues,
            "failed_checks": total_failed_checks,
            "files_checked": len(all_results),
            "summary": {
                "business_logic": {
                    "critical_issues": total_critical_issues,
                    "warning_issues": total_warning_issues,
                }
            },
        }

        # Track in simple history file
        history_file = Path("reports/consistency_history.json")
        history = []

        if history_file.exists():
            try:
                with open(history_file, "r") as f:
                    history = json.load(f)
            except:
                history = []

        history.append(
            {
                "timestamp": datetime.now().isoformat(),
                "overall_status": aggregated_results["overall_status"],
                "total_issues": aggregated_results["total_issues"],
                "critical_issues": aggregated_results["summary"]["business_logic"][
                    "critical_issues"
                ],
                "warning_issues": aggregated_results["summary"]["business_logic"][
                    "warning_issues"
                ],
            }
        )

        # Keep only last 90 days
        cutoff = datetime.now().replace(
            hour=0, minute=0, second=0, microsecond=0
        ) - timedelta(days=90)
        history = [
            entry
            for entry in history
            if datetime.fromisoformat(entry["timestamp"]) > cutoff
        ]

        with open(history_file, "w") as f:
            json.dump(history, f, indent=2)

        # Send alerts if needed
        send_alerts(all_alerts, config, logger)

        # Generate and save summary report
        summary_report = generate_summary_report(aggregated_results, all_alerts, config)
        summary_path = (
            Path("reports") / f"daily_summary_{datetime.now().strftime('%Y%m%d')}.txt"
        )

        with open(summary_path, "w", encoding="utf-8") as f:
            f.write(summary_report)

        logger.info(f"Daily summary saved: {summary_path}")
        logger.info(f"Daily check completed. Status: {overall_status}")

        # Print summary to console
        print("\n" + "=" * 80)
        print("DAILY CONSISTENCY CHECK COMPLETED")
        print("=" * 80)
        print(
            f"Status: {'❌ ISSUES DETECTED' if overall_status == 'failed' else '✅ ALL GOOD'}"
        )
        print(f"Files checked: {len(all_results)}")
        print(f"Total issues: {total_issues}")
        print(f"Alerts triggered: {len(all_alerts)}")
        print(f"Summary report: {summary_path}")
        print("=" * 80)

        # Exit with appropriate code
        sys.exit(0 if overall_status == "passed" else 1)

    except Exception as e:
        logger.error(f"Critical error in daily check: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
