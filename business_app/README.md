# Django Business App

A comprehensive business management system built with Django, designed for managing customer accounts, job tracking, inventory, and payments.

## Features

- **User Management**: Customer and staff authentication with role-based access control
- **Job Tracking**: Complete job lifecycle management with approval workflows
- **Inventory Management**: Track materials (envelopes, papers, lamination), stock levels, and usage
- **Payment Processing**: Record and manage customer payments with detailed tracking
- **Reporting**: Generate business reports and analytics
- **Backup System**: Automated database backups with restore functionality
- **Responsive UI**: Mobile-friendly interface with customizable themes

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- Virtual environment tool (venv or virtualenv)

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd business_app
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Copy the example environment file and update with your settings:
   ```bash
   cp .env.example .env
   ```
   
   Edit the `.env` file to configure:
   - Database settings
   - Secret key
   - Email configuration
   - Redis settings for Celery

5. **Run database migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create a superuser (admin) account**
   ```bash
   python manage.py createsuperuser
   ```

7. **Collect static files**
   ```bash
   python manage.py collectstatic
   ```

8. **Run the development server**
   ```bash
   python manage.py runserver
   ```

   The application will be available at `http://127.0.0.1:8000/`

## Admin Login

After creating a superuser account, you can access the admin panel at:
`http://127.0.0.1:8000/admin/`

Use the credentials you created during the `createsuperuser` step.

For initial setup, you can use these dummy credentials:
- Username: `admin`
- Password: `admin123`

**Note**: Change these credentials immediately in a production environment.

## Backup and Restore System

The application includes a robust backup and restore system:

### Creating Backups
Backups are automatically created using Django management commands:
```bash
python manage.py backup_db
```

### Restoring Backups
To restore from a backup file:
```bash
python manage.py restore_db path/to/backup.sql
```

### Automatic Cleanup
Old backups are automatically cleaned up with:
```bash
python manage.py cleanup_old_backups
```

## Project Structure

```
business_app/
├── accounts/          # User authentication and profiles
├── core/              # Shared configurations and utilities
├── jobs/              # Job tracking and management
├── management/        # Inventory and materials management
├── payments/          # Payment processing
├── reports/           # Reporting functionality
├── static/            # Static CSS, JS, and image files
├── templates/         # HTML templates
├── manage.py          # Django management script
├── requirements.txt   # Python dependencies
└── .env               # Environment variables (not in version control)
```

## GitHub Setup

To push this project to GitHub:

1. **Create a new repository on GitHub**

2. **Initialize git in your project directory**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   ```

3. **Connect to your GitHub repository**
   ```bash
   git remote add origin https://github.com/yourusername/your-repo-name.git
   ```

4. **Push to GitHub**
   ```bash
   git push -u origin main
   ```

## Technologies Used

- **Backend**: Django 5.2.5
- **Database**: PostgreSQL (with SQLite support for development)
- **Task Queue**: Celery 5.5.3 with Redis 6.4.0
- **Frontend**: HTML, CSS, JavaScript with Tailwind CSS
- **Static Files**: WhiteNoise for serving in production
- **Deployment**: Gunicorn 23.0.0
- **Forms**: django-crispy-forms, django-widget-tweaks
- **Environment Management**: django-environ

## License

This project is proprietary and intended for business use. All rights reserved.