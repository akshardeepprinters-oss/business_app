# Circular Import Fix

## Problem
There was a circular import issue between the jobs and payments models:
- `jobs/models.py` was importing `Payment` from `payments.models`
- `payments/models.py` was importing `Job` from `jobs.models`

This created a circular dependency that prevented Django from starting the server.

## Solution
Used string references instead of direct imports to break the circular dependency:

### In `jobs/models.py`:
- Removed: `from payments.models import Payment`
- Kept the model definitions without direct references to Payment

### In `payments/models.py`:
- Removed: `from jobs.models import Job`
- Changed the ManyToManyField definition from:
  ```python
  jobs = models.ManyToManyField(
      Job,  # Direct reference
      through='PaymentJob',
      blank=True,
      help_text="Jobs that this payment is applied to"
  )
  ```
  to:
  ```python
  jobs = models.ManyToManyField(
      'jobs.Job',  # String reference
      through='PaymentJob',
      blank=True,
      help_text="Jobs that this payment is applied to"
  )
  ```

### In `PaymentJob` model:
- Changed the ForeignKey definition from:
  ```python
  job = models.ForeignKey(Job, on_delete=models.CASCADE)  # Direct reference
  ```
  to:
  ```python
  job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE)  # String reference
  ```

## Why This Works
Django supports string references for model relationships to handle exactly this type of circular import scenario. When Django encounters a string reference like `'jobs.Job'`, it resolves it at runtime after all models have been loaded, eliminating the circular import issue.

## Benefits
1. Maintains all the functionality of the models
2. Eliminates the circular import error
3. Follows Django best practices for handling inter-app model relationships
4. Allows the server to start successfully

## Testing
After implementing this fix:
1. The server starts without errors
2. All model relationships work correctly
3. The Payment Management page displays the required information
4. Job entry with automatic payment creation works as expected