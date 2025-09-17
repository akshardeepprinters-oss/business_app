# Template Organization

This directory contains the organized templates for the Business App, separated by app modules for better maintainability and clarity.

## Directory Structure

### Root Templates
- `base.html`: Main base template for all pages
- `login.html`: Login page template

### App Directories
- **accounts/**: User management, dashboard, payment management
- **jobs/**: Job creation, entry, and tracking
- **payments/**: Payment recording, approval, history
- **management/**: Administrative management features

## Template Inheritance

All templates now extend the main base template:
- `{% extends "base.html" %}`

## Benefits of This Organization

1. **App-based Organization**: Templates are organized by app modules
2. **Clarity**: Easier to locate templates related to specific functionality
3. **Maintainability**: Easier to manage and update templates by app
4. **Consistency**: Unified look and feel across all pages
5. **Scalability**: Easy to add new apps or modify existing ones

## Usage

When creating new templates:
1. Determine the appropriate app folder (accounts/jobs/payments/management)
2. Extend the main base.html template
3. Place the template in the appropriate subfolder
4. Update any view references to point to the new template location

## Role-based Display

Role-specific content is handled through:
1. Context variables in views
2. Template tags and filters
3. Conditional rendering in templates
4. The template_utils.py helper functions
