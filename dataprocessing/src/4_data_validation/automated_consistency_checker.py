"""
Automated Data Consistency Checker

This module provides automated periodic consistency checks with:
- Scheduled execution
- Alert system for critical issues
- Historical tracking of data quality
- Integration with monitoring systems

Author: Senior Data Quality Engineer
"""

import polars as pl
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import json
import warnings
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
from typing import Dict, List, Optional, Union
import schedule
import time
import threading
from dataclasses import dataclass, asdict

warnings.filterwarnings('ignore')

from .consistency_checker import DataConsistencyChecker

@dataclass
class AlertConfig:
    """Configuration for alerts"""
    email_enabled: bool = False
    email_recipients: List[str] = None
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    alert_on_critical: bool = True
    alert_on_warnings: bool = False
    alert_threshold_critical: int = 1
    alert_threshold_warning: int = 10

@dataclass
class AutomationConfig:
    """Configuration for automated checks"""
    enabled: bool = True
    schedule_interval: str = "daily"  # daily, hourly, weekly
    data_paths: List[str] = None
    report_directory: str = "reports"
    history_file: str = "consistency_history.json"
    retention_days: int = 90

class AlertSystem:
    """Alert system for consistency check results"""

    def __init__(self, config: AlertConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)

    def send_email_alert(self, subject: str, body: str) -> bool:
        """Send email alert for critical issues"""
        if not self.config.email_enabled or not self.config.email_recipients:
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.config.smtp_username
            msg['To'] = ', '.join(self.config.email_recipients)
            msg['Subject'] = f"🚨 DATA QUALITY ALERT: {subject}"

            msg.attach(MIMEText(body, 'html'))

            server = smtplib.SMTP(self.config.smtp_server, self.config.smtp_port)
            server.starttls()
            server.login(self.config.smtp_username, self.config.smtp_password)
            text = msg.as_string()
            server.sendmail(self.config.smtp_username, self.config.email_recipients, text)
            server.quit()

            self.logger.info(f"Alert email sent to {len(self.config.email_recipients)} recipients")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send alert email: {str(e)}")
            return False

    def check_and_alert(self, results: Dict, report_content: str) -> None:
        """Check results and send alerts if needed"""
        critical_issues = results.get('summary', {}).get('business_logic', {}).get('critical_issues', 0)
        warning_issues = results.get('summary', {}).get('business_logic', {}).get('warning_issues', 0)

        # Critical alert - loss making sales
        if self.config.alert_on_critical and critical_issues >= self.config.alert_threshold_critical:
            subject = f"CRITICAL: {critical_issues} Loss-Making Sales Detected"
            body = f"""
            <h2>🚨 CRITICAL DATA QUALITY ALERT</h2>
            <p><strong>Issue:</strong> {critical_issues} transactions with loss-making sales detected</p>
            <p><strong>Timestamp:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

            <h3>Impact Assessment:</h3>
            <ul>
                <li>Financial loss from selling below cost</li>
                <li>Potential data entry errors</li>
                <li>Requires immediate business review</li>
            </ul>

            <p><strong>Full Report:</strong></p>
            <pre>{report_content[:1000]}...</pre>

            <p><em>This is an automated alert from the Data Consistency Checker</em></p>
            """
            self.send_email_alert(subject, body)

        # Warning alert - high margins
        elif self.config.alert_on_warnings and warning_issues >= self.config.alert_threshold_warning:
            subject = f"WARNING: {warning_issues} High Margin Sales Detected"
            body = f"""
            <h2>⚠️ DATA QUALITY WARNING</h2>
            <p><strong>Issue:</strong> {warning_issues} transactions with unusually high margins (>50%) detected</p>
            <p><strong>Timestamp:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

            <h3>Potential Issues:</h3>
            <ul>
                <li>Pricing strategy review needed</li>
                <li>Competitive positioning check</li>
                <li>Data accuracy verification</li>
            </ul>

            <p><em>This is an automated alert from the Data Consistency Checker</em></p>
            """
            self.send_email_alert(subject, body)

class QualityHistoryTracker:
    """Track historical data quality metrics"""

    def __init__(self, history_file: str = "consistency_history.json"):
        self.history_file = Path(history_file)
        self.history = self.load_history()

    def load_history(self) -> List[Dict]:
        """Load historical consistency check results"""
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load history file: {e}")
                return []
        return []

    def save_history(self) -> None:
        """Save historical results to file"""
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self.history, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving history: {e}")

    def add_result(self, results: Dict) -> None:
        """Add new consistency check result to history"""
        result_entry = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': results.get('overall_status'),
            'total_issues': results.get('total_issues'),
            'failed_checks': results.get('failed_checks'),
            'details': results.get('summary', {}),
            'critical_issues': results.get('summary', {}).get('business_logic', {}).get('critical_issues', 0),
            'warning_issues': results.get('summary', {}).get('business_logic', {}).get('warning_issues', 0)
        }

        self.history.append(result_entry)

        # Keep only recent history
        cutoff_date = datetime.now() - timedelta(days=90)
        self.history = [
            entry for entry in self.history
            if datetime.fromisoformat(entry['timestamp']) > cutoff_date
        ]

        self.save_history()

    def get_trends(self, days: int = 30) -> Dict:
        """Get quality trends over the specified period"""
        cutoff_date = datetime.now() - timedelta(days=days)

        recent_history = [
            entry for entry in self.history
            if datetime.fromisoformat(entry['timestamp']) > cutoff_date
        ]

        if not recent_history:
            return {}

        trends = {
            'period_days': days,
            'total_checks': len(recent_history),
            'avg_critical_issues': sum(entry.get('critical_issues', 0) for entry in recent_history) / len(recent_history),
            'avg_warning_issues': sum(entry.get('warning_issues', 0) for entry in recent_history) / len(recent_history),
            'failure_rate': sum(1 for entry in recent_history if entry.get('overall_status') == 'failed') / len(recent_history),
            'latest_status': recent_history[-1].get('overall_status') if recent_history else 'unknown'
        }

        return trends

class AutomatedConsistencyChecker:
    """Automated consistency checker with scheduling and alerts"""

    def __init__(self,
                 alert_config: Optional[AlertConfig] = None,
                 automation_config: Optional[AutomationConfig] = None):

        self.alert_config = alert_config or AlertConfig()
        self.automation_config = automation_config or AutomationConfig()

        self.alert_system = AlertSystem(self.alert_config)
        self.history_tracker = QualityHistoryTracker(self.automation_config.history_file)

        # Setup logging
        logging.basicConfig(
            filename='logs/consistency_checker.log',
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)

        self.is_running = False
        self.scheduler_thread = None

    def run_single_check(self, data_path: Union[str, Path], save_report: bool = True) -> Dict:
        """Run a single consistency check"""
        self.logger.info(f"Starting consistency check for: {data_path}")

        try:
            # Load and check data
            df = pl.read_parquet(data_path) if str(data_path).endswith('.parquet') else pl.read_csv(data_path)

            checker = DataConsistencyChecker(df)
            results = checker.run_all_checks()
            report = checker.get_detailed_report()

            # Save report if requested
            if save_report and self.automation_config.report_directory:
                report_dir = Path(self.automation_config.report_directory)
                report_dir.mkdir(exist_ok=True)

                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                report_file = report_dir / f"automated_consistency_report_{timestamp}.txt"

                with open(report_file, 'w', encoding='utf-8') as f:
                    f.write(report)

                self.logger.info(f"Report saved to: {report_file}")

            # Track in history
            self.history_tracker.add_result(results)

            # Send alerts if needed
            self.alert_system.check_and_alert(results, report)

            self.logger.info(f"Consistency check completed. Status: {results.get('overall_status')}")
            return results

        except Exception as e:
            self.logger.error(f"Error during consistency check: {str(e)}")
            return {'error': str(e)}

    def run_batch_checks(self, data_paths: List[Union[str, Path]] = None) -> Dict:
        """Run consistency checks on multiple data files"""
        paths_to_check = data_paths or self.automation_config.data_paths or []

        if not paths_to_check:
            self.logger.warning("No data paths specified for batch checks")
            return {}

        batch_results = {}

        for path in paths_to_check:
            path_obj = Path(path)
            if path_obj.exists():
                batch_results[str(path)] = self.run_single_check(path)
            else:
                self.logger.warning(f"Data path does not exist: {path}")
                batch_results[str(path)] = {'error': 'File not found'}

        return batch_results

    def start_automated_schedule(self) -> None:
        """Start the automated scheduling system"""
        if not self.automation_config.enabled:
            self.logger.info("Automated scheduling is disabled")
            return

        def scheduled_job():
            self.logger.info("Running scheduled consistency checks")
            self.run_batch_checks()

        # Setup schedule based on configuration
        if self.automation_config.schedule_interval == "hourly":
            schedule.every().hour.do(scheduled_job)
        elif self.automation_config.schedule_interval == "daily":
            schedule.every().day.at("06:00").do(scheduled_job)
        elif self.automation_config.schedule_interval == "weekly":
            schedule.every().monday.at("06:00").do(scheduled_job)
        else:
            self.logger.error(f"Invalid schedule interval: {self.automation_config.schedule_interval}")
            return

        self.is_running = True
        self.logger.info(f"Automated consistency checker started with {self.automation_config.schedule_interval} schedule")

        # Run initial check
        scheduled_job()

        # Start scheduler loop
        while self.is_running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

    def stop_automated_schedule(self) -> None:
        """Stop the automated scheduling system"""
        self.is_running = False
        self.logger.info("Automated consistency checker stopped")

    def get_quality_dashboard(self) -> str:
        """Generate a quality dashboard report"""
        trends_30d = self.history_tracker.get_trends(30)
        trends_7d = self.history_tracker.get_trends(7)

        dashboard = f"""
================================================================================
DATA QUALITY DASHBOARD
================================================================================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

🔍 QUALITY TRENDS (Last 30 Days):
   Total Checks Run: {trends_30d.get('total_checks', 0)}
   Average Critical Issues: {trends_30d.get('avg_critical_issues', 0):.2f}
   Average Warning Issues: {trends_30d.get('avg_warning_issues', 0):.2f}
   Failure Rate: {trends_30d.get('failure_rate', 0):.1%}
   Latest Status: {'✅ GOOD' if trends_30d.get('latest_status') == 'passed' else '❌ ISSUES'}

🔍 QUALITY TRENDS (Last 7 Days):
   Total Checks Run: {trends_7d.get('total_checks', 0)}
   Average Critical Issues: {trends_7d.get('avg_critical_issues', 0):.2f}
   Average Warning Issues: {trends_7d.get('avg_warning_issues', 0):.2f}
   Failure Rate: {trends_7d.get('failure_rate', 0):.1%}

⚠️ ALERT CONFIGURATION:
   Email Alerts: {'Enabled' if self.alert_config.email_enabled else 'Disabled'}
   Critical Alert Threshold: {self.alert_config.alert_threshold_critical}
   Warning Alert Threshold: {self.alert_config.alert_threshold_warning}
   Recipients: {len(self.alert_config.email_recipients) if self.alert_config.email_recipients else 0}

🔄 AUTOMATION STATUS:
   Status: {'Running' if self.is_running else 'Stopped'}
   Schedule: {self.automation_config.schedule_interval}
   Data Paths: {len(self.automation_config.data_paths) if self.automation_config.data_paths else 0}

================================================================================
"""
        return dashboard

def create_default_config() -> tuple[AlertConfig, AutomationConfig]:
    """Create default configuration for automated checker"""

    # Alert configuration
    alert_config = AlertConfig(
        email_enabled=False,  # Set to True and configure SMTP for email alerts
        email_recipients=[],  # Add email addresses
        alert_on_critical=True,
        alert_on_warnings=True,
        alert_threshold_critical=1,
        alert_threshold_warning=10
    )

    # Automation configuration
    automation_config = AutomationConfig(
        enabled=True,
        schedule_interval="daily",  # Options: hourly, daily, weekly
        data_paths=[
            "data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet",
            "data/2_cleaned/fmcg_sales_cleaned.parquet"
        ],
        report_directory="reports",
        history_file="reports/consistency_history.json",
        retention_days=90
    )

    return alert_config, automation_config

if __name__ == "__main__":
    # Example usage
    alert_config, automation_config = create_default_config()

    # Create automated checker
    checker = AutomatedConsistencyChecker(alert_config, automation_config)

    # Print dashboard
    print(checker.get_quality_dashboard())

    # Run single check
    data_path = Path("data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet")
    if data_path.exists():
        results = checker.run_single_check(data_path)
        print(f"\nSingle check completed. Status: {results.get('overall_status', 'unknown')}")

    # Start automated schedule (uncomment to run continuously)
    # checker.start_automated_schedule()
