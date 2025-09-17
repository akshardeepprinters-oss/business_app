# Job and Payment Relationship

```mermaid
erDiagram
    JOB ||--o{ PAYMENT_JOB : has
    PAYMENT ||--o{ PAYMENT_JOB : includes
    CUSTOMER_PROFILE ||--o{ PAYMENT : makes
    JOB {
        int id PK
        string job_no
        date date
        string party_name
        string job_size
        string paper
        string quantity
        decimal total
        decimal received
        decimal bal_amt
        string payment_type
        boolean is_fully_paid
    }
    PAYMENT {
        int id PK
        string user_id
        decimal amount
        string status
        datetime created_at
        datetime updated_at
        boolean is_deleted
    }
    PAYMENT_JOB {
        int id PK
        int payment_id FK
        int job_id FK
        decimal amount_applied
    }
    CUSTOMER_PROFILE {
        int id PK
        string customer_id
        string press_name
        string whatsapp_number
        decimal balance
    }
```

## Relationship Explanation

1. **Job** - Represents a job entry with total amount, received amount, and balance
2. **Payment** - Represents a payment made by a customer
3. **PaymentJob** - Through model that links payments to jobs with the amount applied to each job
4. **CustomerProfile** - Contains customer information including balance

## Key Relationships

- A **Job** can have multiple **PaymentJob** entries (multiple payments can be applied to a job)
- A **Payment** can have multiple **PaymentJob** entries (a payment can be applied to multiple jobs)
- A **CustomerProfile** can have multiple **Payment** entries (a customer can make multiple payments)

## Business Logic

1. When a job is created with a received amount > 0:
   - A payment is automatically created
   - A PaymentJob entry is created linking the payment to the job
   - The job's received and balance amounts are updated
   - If balance is 0, the job is marked as fully paid

2. When a subsequent payment is made:
   - The payment is applied to jobs with outstanding balances
   - Job balances are updated accordingly
   - Jobs are marked as fully paid when their balance reaches 0
   - PaymentJob entries are created/updated to track the amounts applied