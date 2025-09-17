# Business App - ERP System

A comprehensive ERP system for printing businesses with role-based access control, job management, and customer tracking.

## 🚀 Features

### Authentication System
- Clean login page with User ID and Password fields
- Remember Me functionality (extends session to 7 days if checked)
- Automatic role-based redirection after login:
  * Admin → Admin Dashboard
  * Staff → Staff Dashboard
  * Customer → Job Lists page
- Automatic logout with page refresh back to login

### Role-Based Access Control
- **Admin (Superuser)**: Full access to all system features
- **Staff**: Limited access to customer management and job creation
- **Customer**: Access to own jobs and payment history

## 🛠️ Technology Stack

- **Backend**: Django 5.2.5
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Styling**: Bootstrap 5, Custom CSS
- **Icons**: Font Awesome
- **Database**: SQLite (default, configurable for production)
- **Task Queue**: Celery with Redis
- **Static Files**: WhiteNoise

## 📁 Project Structure

```
business_app/
├── accounts/          # User management and authentication
├── jobs/              # Job management and tracking
├── payments/          # Payment processing
├── management/        # Business management (suppliers, stock, etc.)
├── templates/         # HTML templates
├── static/            # CSS, JS, and images
├── media/             # User uploads
├── core/              # Core Django settings and configuration
└── requirements.txt   # Python dependencies
```

## 🔧 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)
- Git (optional, for cloning the repository)

### 1. Clone the Repository
```bash
git clone <repository-url>
cd business_app
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Database Migrations
```bash
python manage.py migrate
```

### 5. Create Superuser (Admin)
```bash
python manage.py createsuperuser
```
Follow the prompts to create an admin user with:
- Username (e.g., admin)
- Email (optional)
- Password (minimum 8 characters)

### 6. Collect Static Files
```bash
python manage.py collectstatic
```

### 7. Run the Development Server
```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## 👥 User Roles & Login

### Default Login Credentials
After creating a superuser, you can log in with:
- **Username**: The username you created during step 5
- **Password**: The password you created during step 5

### Role-Based User Creation
1. **Admin Users**: Created with superuser privileges
2. **Staff Users**: Username starting with 'S' (e.g., S001, S002)
3. **Customer Users**: Username starting with 'C' (e.g., C001, C002)

The system automatically detects the user role based on the username prefix.

## 🔄 Workflow

### Login Process
1. Navigate to `http://127.0.0.1:8000/accounts/login/`
2. Enter User ID and Password
3. Check "Remember me" to extend session to 7 days
4. Click Login
5. System automatically redirects based on user role

### Logout Process
1. Click the Logout button in the top navigation bar
2. Page automatically refreshes back to the login page
3. Session is terminated

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📞 Support

For support and questions, please contact the development team or create an issue in the repository.

---

**Note**: This system is designed for production use and includes comprehensive error handling, security measures, and user experience optimizations.