# Reports & Dashboard Module

This module provides comprehensive reporting and dashboard functionality for the printing & packaging ERP system.

## Features

### 1. Job Reports
- **Job-wise Profitability**: Revenue vs. costs analysis
- **Completed Jobs**: Jobs completed by date/party
- **Payment Status**: Credit, received, pending balances
- **Top Customers**: Customers ranked by revenue

### 2. Material Reports
- **Paper Consumption**: By type, size, quantity
- **CTP Usage**: By size, cost
- **Lamination Usage**: Costs and utilization
- **Envelope Jobs**: Related costs and statistics

### 3. Financial Reports
- **Sales Trends**: Daily/weekly/monthly trends
- **Collections**: Collections vs. outstanding balances
- **Expense Breakdown**: By category
- **Profit & Loss**: Detailed vs. summary views

### 4. Customer Reports
- **Customer Ledger**: Jobs, payments, balances
- **Credit vs. Cash**: Customer segmentation
- **Value Segmentation**: High-value vs. low-value customers

### 5. Staff Reports
- **Salary Summary**: Basic, OT, leave adjustments
- **Overtime Analysis**: Cost analysis
- **Staff Payouts**: Total payout tracking

### 6. Management Dashboards
- **KPI Dashboard**: Revenue, expense, profit trends
- **Cost Contribution**: Paper, lamination, salaries, etc.
- **Financial Health**: Cash flow, outstanding, net profit

## Implementation Details

### Technologies Used
- **Django**: Backend framework
- **Chart.js**: Data visualization
- **Tailwind CSS**: Responsive UI design
- **HTML/CSS/JavaScript**: Frontend components

### Key Components

#### Views (`views.py`)
- Dashboard views for summary metrics
- Report views for each report type
- API endpoints for dynamic data loading
- Date filtering and data aggregation

#### Templates (`templates/reports/`)
- Dashboard templates with charts
- Individual report templates
- Navigation menu
- Base template for consistent styling

#### URLs (`urls.py`)
- Organized URL patterns for all reports
- API endpoints for dynamic data
- Export functionality routes

## Usage

### Accessing Reports
1. Navigate to the Reports section from the main menu
2. Select the desired report category
3. Apply date filters as needed
4. View data in table or chart format
5. Export to Excel or PDF if needed

### Dashboard Features
- Real-time KPI metrics
- Interactive charts
- Date range filtering
- Responsive design for all devices

## Data Model Relationships

The reports module leverages existing models:
- **Jobs** (`jobs.Job`): Primary data source for most reports
- **Customers** (`accounts.CustomerProfile`): Customer information
- **Payments** (`payments.Payment`): Payment tracking
- **Materials** (`management.*`): Material consumption data

## Performance Considerations

- Optimized database queries using `select_related` and `prefetch_related`
- Aggregation functions for efficient data processing
- Caching strategies for frequently accessed data
- Pagination for large datasets

## Future Enhancements

- Real-time data updates
- Custom report builder
- Advanced filtering options
- Email scheduling for reports
- Mobile-specific dashboard views