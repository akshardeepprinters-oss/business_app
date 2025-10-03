#!/usr/bin/env python3
"""
Script to create default themes for the Business App ERP system.
This script can be run to populate the database with default theme settings.
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.apps import apps

def create_default_themes():
    """Create default themes for the application"""
    
    # Get models dynamically to avoid import issues
    ThemeSettings = apps.get_model('core', 'ThemeSettings')
    UserRoleTheme = apps.get_model('core', 'UserRoleTheme')
    
    # Create global theme settings (inactive by default)
    global_theme, created = ThemeSettings.objects.get_or_create(
        name="Default Global Theme",
        defaults={
            'primary_color_start': '#9966CC',
            'primary_color_end': '#50C878',
            'secondary_color_start': '#FFA500',
            'secondary_color_end': '#FF69B4',
            'is_active': False
        }
    )
    
    if created:
        print("Created global theme settings")
    else:
        print("Global theme settings already exist")
    
    # Create Admin role theme - Professional gradient (Blue → Purple)
    admin_theme, created = UserRoleTheme.objects.get_or_create(
        role='admin',
        defaults={
            'primary_color_start': '#4F46E5',  # Blue
            'primary_color_end': '#7C3AED',    # Purple
            'secondary_color_start': '#60A5FA', # Light Blue
            'secondary_color_end': '#A78BFA',   # Light Purple
            'gradient_angle': 135,
            'gradient_type': 'linear'
        }
    )
    
    if created:
        print("Created Admin role theme")
    else:
        print("Admin role theme already exists")
    
    # Create Staff role theme - Subtle gradient (Green → Teal)
    staff_theme, created = UserRoleTheme.objects.get_or_create(
        role='staff',
        defaults={
            'primary_color_start': '#10B981',  # Green
            'primary_color_end': '#06B6D4',    # Teal
            'secondary_color_start': '#34D399', # Light Green
            'secondary_color_end': '#22D3EE',   # Light Teal
            'gradient_angle': 135,
            'gradient_type': 'linear'
        }
    )
    
    if created:
        print("Created Staff role theme")
    else:
        print("Staff role theme already exists")
    
    # Create Customer role theme - Friendly gradient (Orange → Pink)
    customer_theme, created = UserRoleTheme.objects.get_or_create(
        role='customer',
        defaults={
            'primary_color_start': '#F59E0B',  # Orange
            'primary_color_end': '#EC4899',    # Pink
            'secondary_color_start': '#FBBF24', # Light Orange
            'secondary_color_end': '#F472B6',   # Light Pink
            'gradient_angle': 135,
            'gradient_type': 'linear'
        }
    )
    
    if created:
        print("Created Customer role theme")
    else:
        print("Customer role theme already exists")

if __name__ == "__main__":
    print("Creating default themes...")
    create_default_themes()
    print("Done!")