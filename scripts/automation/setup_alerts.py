#!/usr/bin/env python3
"""
Setup Script for Data Quality Alerts and Automation

This script helps configure email alerts and automated scheduling
for data consistency checks.

Usage:
    python setup_alerts.py

Author: Senior Data Quality Engineer
"""

import getpass
import json
import os
import platform
from pathlib import Path


def setup_email_alerts():
    """Setup email alerts configuration"""
    print("\n📧 EMAIL ALERTS SETUP")
    print("=" * 50)

    config_file = Path("config/automated_checks_config.json")

    # Load existing config
    if config_file.exists():
        with open(config_file, "r") as f:
            config = json.load(f)
    else:
        print("❌ Config file not found. Please run the consistency checker first.")
        return

    # Ask user about email alerts
    enable_email = (
        input("Enable email alerts for critical data issues? (y/n): ").lower().strip()
    )

    if enable_email in ["y", "yes"]:
        print(
            "\n⚠️  IMPORTANT: For Gmail, you'll need an App Password, not your regular password."
        )
        print("   Go to: https://myaccount.google.com/apppasswords")

        smtp_username = input("Email address (sender): ").strip()
        smtp_password = getpass.getpass("App Password (hidden): ").strip()

        recipients_input = input("Recipient emails (comma-separated): ").strip()
        recipients = [
            email.strip() for email in recipients_input.split(",") if email.strip()
        ]

        # Update config
        config["email_alerts"] = {
            "enabled": True,
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_username": smtp_username,
            "smtp_password": smtp_password,
            "recipients": recipients,
        }

        print(f"✅ Email alerts configured for {len(recipients)} recipients")

    else:
        config["email_alerts"]["enabled"] = False
        print("✅ Email alerts disabled")

    # Save config
    with open(config_file, "w") as f:
        json.dump(config, f, indent=2)

    print(f"✅ Configuration saved to {config_file}")


def setup_scheduling():
    """Setup automated scheduling"""
    print("\n⏰ SCHEDULING SETUP")
    print("=" * 50)

    system = platform.system().lower()

    if system == "windows":
        setup_windows_scheduler()
    elif system in ["linux", "darwin"]:  # Linux or macOS
        setup_cron_scheduler()
    else:
        print(f"❌ Unsupported operating system: {system}")
        print(
            "   Please manually schedule: python scripts/automation/run_daily_consistency_check.py"
        )


def setup_windows_scheduler():
    """Setup Windows Task Scheduler"""
    print("📋 WINDOWS TASK SCHEDULER SETUP")
    print("-" * 40)

    script_path = Path("scripts/automation/run_daily_consistency_check.py").absolute()
    project_dir = Path.cwd().absolute()

    print("To set up automated scheduling on Windows:")
    print()
    print("1. Open Task Scheduler (search for it in Start menu)")
    print("2. Click 'Create Basic Task'")
    print("3. Name: 'Daily Data Consistency Check'")
    print("4. Trigger: Daily at 6:00 AM")
    print("5. Action: Start a program")
    print("6. Program/script:", str(Path("python.exe").absolute()))
    print("7. Arguments:", str(script_path))
    print("8. Start in:", str(project_dir))
    print()
    print("Alternatively, you can run this command as Administrator:")
    print()
    print(
        'schtasks /create /tn "DataConsistencyCheck" /tr "\\"'
        + str(Path("python.exe").absolute())
        + '\\" '
        + str(script_path)
        + '" /sc daily /st 06:00 /ru '
        + os.getlogin()
    )


def setup_cron_scheduler():
    """Setup Linux/macOS cron job"""
    print("📋 CRON SCHEDULER SETUP")
    print("-" * 40)

    script_path = Path("scripts/automation/run_daily_consistency_check.py").absolute()
    project_dir = Path.cwd()

    print("To set up automated scheduling on Linux/macOS:")
    print()
    print("1. Open terminal and run: crontab -e")
    print("2. Add this line to run daily at 6:00 AM:")
    print()
    print(f"0 6 * * * cd {project_dir} && python {script_path}")
    print()
    print("Or run this command directly:")
    print()
    print(
        f'(crontab -l ; echo "0 6 * * * cd {project_dir} && python {script_path}") | crontab -'
    )


def create_bat_file():
    """Create a Windows batch file for easy scheduling"""
    print("\n📄 CREATING WINDOWS BATCH FILE")
    print("-" * 40)

    script_path = Path("scripts/automation/run_daily_consistency_check.py").absolute()
    project_dir = Path.cwd()

    bat_content = f"""@echo off
cd /d "{project_dir}"
python "{script_path}"
pause
"""

    bat_file = Path("scripts/automation/run_daily_consistency_check.bat")
    with open(bat_file, "w") as f:
        f.write(bat_content)

    print(f"✅ Created batch file: {bat_file}")
    print("   You can use this batch file directly in Task Scheduler")


def test_configuration():
    """Test the current configuration"""
    print("\n🧪 TESTING CONFIGURATION")
    print("-" * 40)

    config_file = Path("config/automated_checks_config.json")

    if not config_file.exists():
        print("❌ Config file not found")
        return False

    with open(config_file, "r") as f:
        config = json.load(f)

    # Check data paths
    print("Checking data paths...")
    missing_paths = []
    for path in config.get("data_paths", []):
        if not Path(path).exists():
            missing_paths.append(path)

    if missing_paths:
        print(f"⚠️  Missing data files: {missing_paths}")
    else:
        print(f"✅ All {len(config['data_paths'])} data files found")

    # Check email config
    email_config = config.get("email_alerts", {})
    if email_config.get("enabled"):
        if not email_config.get("smtp_username") or not email_config.get("recipients"):
            print("⚠️  Email alerts enabled but configuration incomplete")
        else:
            print(
                f"✅ Email alerts configured for {len(email_config['recipients'])} recipients"
            )
    else:
        print("📧 Email alerts disabled (consider enabling for critical issues)")

    return True


def main():
    """Main setup function"""
    print("🚀 DATA QUALITY ALERTS & AUTOMATION SETUP")
    print("=" * 60)

    # Test current configuration
    if not test_configuration():
        return

    # Setup email alerts
    setup_email_alerts()

    # Setup scheduling
    setup_scheduling()

    # Create batch file for Windows
    if platform.system().lower() == "windows":
        create_bat_file()

    print("\n🎉 SETUP COMPLETE!")
    print("=" * 60)
    print("Your data consistency checks are now automated.")
    print()
    print("To test the setup, run:")
    print("python scripts/automation/run_daily_consistency_check.py")
    print()
    print("Reports will be saved in the 'reports/' directory.")


if __name__ == "__main__":
    main()
