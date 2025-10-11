#!/bin/bash
# Script to clean up old backups automatically
# This script should be run daily via cron

# Set the working directory to the Django project root
cd /Users/saurabhgaikwad/business_app/business_app

# Activate the virtual environment
source ../venv/bin/activate

# Run the backup cleanup command
python3 manage.py scheduled_backup_cleanup --days 7

# Deactivate the virtual environment
deactivate