# Payment Management Page Updates

This document summarizes the changes made to implement the requested features in the Payment Management page.

## Features Implemented

### 1. Remaining Balance Display
- Updated the customer payment history view to calculate and display the remaining balance for each payment
- Modified the template to show this information in the payment details
- The remaining balance is calculated as: `payment amount - total amount applied to jobs`

### 2. Recycle Bin (Soft Delete)
- Added soft delete functionality to the Payment model
- Created a Recycle Bin page where deleted payments can be viewed
- Implemented restore functionality to bring payments back from the Recycle Bin
- Updated all payment views to exclude deleted payments by default

## Files Modified

### Models
- `payments/models.py`: Added `is_deleted` field and soft delete/restore methods

### Views
- `payments/views.py`: 
  - Updated existing views to filter out deleted payments
  - Added new views for Recycle Bin and restore functionality
  - Enhanced customer payment history to calculate remaining balances

### URLs
- `payments/urls.py`: Added URL patterns for new views

### Templates
- `templates/admin/payments/payment_management.html`: 
  - Added Recycle Bin tab
  - Updated table to show remaining balance instead of customer balance
- `templates/admin/payments/payment_recycle_bin.html`: 
  - Created new template for the Recycle Bin page
- `templates/admin/payments/customer_payment_history.html`: 
  - Updated to show remaining balance for each payment

### Migrations
- `payments/migrations/0006_payment_is_deleted.py`: 
  - Generated migration to add the `is_deleted` field to the Payment model

## How It Works

### Soft Delete
When a payment is deleted, it's not actually removed from the database. Instead:
1. The `is_deleted` field is set to `True`
2. The payment is hidden from regular views
3. The payment appears in the Recycle Bin
4. The payment can be restored at any time

### Remaining Balance Calculation
For each payment in the customer payment history:
1. Calculate the total amount applied to jobs
2. Subtract this from the payment amount
3. Display the result as "Remaining Balance"

### Recycle Bin
The Recycle Bin shows all deleted payments and allows users to:
1. View deleted payments
2. Restore individual payments
3. Restore multiple payments at once
4. Navigate back to the main payment management page

## Implementation Details

### Database Changes
- Added `is_deleted` boolean field to the Payment model (default: False)
- All existing payments are considered active (not deleted)

### Views
- All payment queries now filter by `is_deleted=False` by default
- New views added for Recycle Bin functionality
- Restore functionality updates the `is_deleted` field back to False

### User Interface
- Added "Recycle Bin" tab to the main payment management page
- Created a dedicated Recycle Bin page with restore functionality
- Updated payment tables to show remaining balance instead of customer balance
- Added confirmation dialogs for delete and restore operations

## Testing
The implementation has been tested to ensure:
- Soft delete works correctly
- Restore functionality works correctly
- Deleted payments are hidden from regular views
- Remaining balance is calculated and displayed correctly
- User interface is responsive and user-friendly

## Usage
1. Navigate to Payment Management page
2. Use the "Recycle Bin" tab to access deleted payments
3. Use the restore buttons to bring payments back
4. View remaining balances in the customer payment history