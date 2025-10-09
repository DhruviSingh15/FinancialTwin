# Financial Twin API Documentation

## Overview
Financial Twin provides a comprehensive REST API for managing personal finances, including transactions, goals, budgets, and advanced features like forecasting and AI chat assistance.

## Base URL
```
http://localhost:5000/api
```

## Authentication
Most endpoints require JWT authentication. Include the token in the Authorization header:
```
Authorization: Bearer <your_jwt_token>
```

## Endpoints

### Authentication

#### Register User
```http
POST /register
Content-Type: application/json

{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "securepassword123",
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "income": 75000
}
```

**Response:**
```json
{
  "message": "User registered successfully",
  "user_id": 1,
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

#### Login User
```http
POST /login
Content-Type: application/json

{
  "username": "john_doe",
  "password": "securepassword123"
}
```

**Response:**
```json
{
  "message": "Login successful",
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "first_name": "John",
    "last_name": "Doe"
  }
}
```

### Transactions

#### Get All Transactions
```http
GET /transactions
Authorization: Bearer <token>
```

**Query Parameters:**
- `page` (optional): Page number for pagination (default: 1)
- `per_page` (optional): Items per page (default: 20)
- `category` (optional): Filter by category
- `type` (optional): Filter by type (income/expense)
- `start_date` (optional): Filter from date (YYYY-MM-DD)
- `end_date` (optional): Filter to date (YYYY-MM-DD)

**Response:**
```json
{
  "transactions": [
    {
      "id": 1,
      "amount": 1500.0,
      "category": "Food & Dining",
      "description": "Grocery shopping",
      "date": "2024-01-15T00:00:00",
      "transaction_type": "expense"
    }
  ],
  "pagination": {
    "page": 1,
    "pages": 5,
    "per_page": 20,
    "total": 100
  }
}
```

#### Add Transaction
```http
POST /transactions
Authorization: Bearer <token>
Content-Type: application/json

{
  "amount": 1500.0,
  "category": "Food & Dining",
  "description": "Grocery shopping",
  "date": "2024-01-15",
  "transaction_type": "expense"
}
```

**Response:**
```json
{
  "message": "Transaction added successfully",
  "transaction_id": 1
}
```

#### Import Transactions (CSV)
```http
POST /transactions/import
Authorization: Bearer <token>
Content-Type: multipart/form-data

file: <csv_file>
```

**CSV Format:**
```csv
date,amount,category,description,type
2024-01-15,1500.0,Food & Dining,Grocery shopping,expense
2024-01-16,50000.0,Salary,Monthly salary,income
```

**Response:**
```json
{
  "message": "Transactions imported successfully",
  "imported_count": 10,
  "errors": []
}
```

### Financial Goals

#### Get All Goals
```http
GET /goals
Authorization: Bearer <token>
```

**Response:**
```json
{
  "goals": [
    {
      "id": 1,
      "title": "Emergency Fund",
      "description": "Save 6 months of expenses",
      "target_amount": 100000.0,
      "current_amount": 25000.0,
      "target_date": "2024-12-31",
      "priority": "high",
      "status": "active",
      "progress_percentage": 25.0
    }
  ]
}
```

#### Add Goal
```http
POST /goals
Authorization: Bearer <token>
Content-Type: application/json

{
  "title": "Emergency Fund",
  "description": "Save 6 months of expenses",
  "target_amount": 100000.0,
  "current_amount": 0.0,
  "target_date": "2024-12-31",
  "priority": "high"
}
```

#### Add Contribution to Goal
```http
POST /goals/{goal_id}/contributions
Authorization: Bearer <token>
Content-Type: application/json

{
  "amount": 5000.0,
  "date": "2024-01-15",
  "note": "Monthly contribution"
}
```

### Budgets

#### Get Budgets for Month
```http
GET /budgets?month=2024-01
Authorization: Bearer <token>
```

**Response:**
```json
{
  "budgets": [
    {
      "id": 1,
      "category": "Food & Dining",
      "amount": 5000.0,
      "spent": 3200.0,
      "remaining": 1800.0,
      "progress_percentage": 64.0
    }
  ],
  "summary": {
    "total_budget": 25000.0,
    "total_spent": 18000.0,
    "remaining": 7000.0,
    "progress_percentage": 72.0
  }
}
```

#### Add Budget
```http
POST /budgets
Authorization: Bearer <token>
Content-Type: application/json

{
  "category": "Food & Dining",
  "amount": 5000.0,
  "month": "2024-01",
  "description": "Monthly food budget"
}
```

### Dashboard & Analytics

#### Get Dashboard Data
```http
GET /dashboard
Authorization: Bearer <token>
```

**Response:**
```json
{
  "income": 75000.0,
  "expenses": 45000.0,
  "savings": 30000.0,
  "savings_rate": 40.0,
  "health_score": 75,
  "recent_transactions": [...],
  "category_breakdown": {
    "Food & Dining": 12000.0,
    "Transportation": 8000.0,
    "Shopping": 15000.0
  }
}
```

#### Get Financial Health Score
```http
GET /health-score
Authorization: Bearer <token>
```

**Response:**
```json
{
  "score": 75,
  "level": "good",
  "insights": [
    "Your savings rate is above average",
    "Consider reducing entertainment expenses"
  ],
  "factors": {
    "savings_rate": 85,
    "expense_ratio": 70,
    "debt_ratio": 80
  }
}
```

#### Get Financial Forecast
```http
GET /forecast?months=6
Authorization: Bearer <token>
```

**Response:**
```json
{
  "forecast": {
    "months": ["2024-02", "2024-03", "2024-04", "2024-05", "2024-06", "2024-07"],
    "income": [75000, 75000, 75000, 75000, 75000, 75000],
    "expenses": [45000, 46000, 47000, 48000, 49000, 50000],
    "savings": [30000, 29000, 28000, 27000, 26000, 25000]
  },
  "trends": {
    "income_trend": "stable",
    "expense_trend": "increasing",
    "savings_trend": "decreasing"
  }
}
```

### What-If Simulations

#### Run Simulation
```http
POST /simulate
Authorization: Bearer <token>
Content-Type: application/json

{
  "scenario": "reduce_entertainment",
  "changes": {
    "entertainment_reduction": 0.3,
    "additional_income": 5000
  },
  "months": 12
}
```

**Response:**
```json
{
  "original": {
    "total_expenses": 540000,
    "total_savings": 360000,
    "savings_rate": 40.0
  },
  "simulated": {
    "total_expenses": 522000,
    "total_savings": 378000,
    "savings_rate": 42.0
  },
  "improvement": {
    "expense_reduction": 18000,
    "savings_increase": 18000,
    "rate_improvement": 2.0
  }
}
```

### AI Chat Assistant

#### Chat with AI Assistant
```http
POST /chat
Authorization: Bearer <token>
Content-Type: application/json

{
  "message": "How can I improve my savings rate?",
  "context": "user_financial_data"
}
```

**Response:**
```json
{
  "response": "Based on your financial data, here are some suggestions to improve your savings rate:",
  "suggestions": [
    "Reduce entertainment expenses by 20%",
    "Consider negotiating lower utility bills",
    "Set up automatic savings transfers"
  ],
  "analysis": {
    "current_savings_rate": 40.0,
    "potential_improvement": 15.0,
    "recommended_actions": [...]
  }
}
```

### Reports

#### Generate Monthly Report
```http
GET /reports/monthly?month=2024-01&format=pdf
Authorization: Bearer <token>
```

**Response:** PDF file download

#### Generate Insights Report
```http
GET /insights
Authorization: Bearer <token>
```

**Response:**
```json
{
  "insights": [
    {
      "type": "spending_pattern",
      "title": "High Entertainment Spending",
      "description": "Your entertainment expenses are 25% higher than average",
      "recommendation": "Consider setting a monthly entertainment budget",
      "impact": "medium"
    }
  ],
  "trends": {
    "spending_trend": "increasing",
    "savings_trend": "stable",
    "category_trends": {...}
  }
}
```

## Error Responses

### Standard Error Format
```json
{
  "error": "Error message",
  "code": "ERROR_CODE",
  "details": "Additional error details"
}
```

### Common Error Codes
- `AUTH_REQUIRED`: Authentication required
- `INVALID_TOKEN`: Invalid or expired token
- `VALIDATION_ERROR`: Invalid input data
- `NOT_FOUND`: Resource not found
- `DUPLICATE_ENTRY`: Resource already exists
- `INSUFFICIENT_FUNDS`: Insufficient funds for operation

## Rate Limiting
- 100 requests per minute per user
- 1000 requests per hour per user

## Testing with cURL

### Login Example
```bash
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "demo",
    "password": "demo123"
  }'
```

### Add Transaction Example
```bash
curl -X POST http://localhost:5000/api/transactions \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 1500.0,
    "category": "Food & Dining",
    "description": "Grocery shopping",
    "date": "2024-01-15",
    "transaction_type": "expense"
  }'
```

### Get Dashboard Example
```bash
curl -X GET http://localhost:5000/api/dashboard \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Web Interface Routes

The application also provides a web interface with the following routes:

- `/` - Root (redirects to login or dashboard)
- `/login` - Login page
- `/register` - Registration page
- `/dashboard` - Main dashboard
- `/transactions` - Transaction management
- `/goals` - Financial goals
- `/budgets` - Budget management
- `/test-setup` - Create demo data

## Data Models

### User
- `id`: Primary key
- `username`: Unique username
- `email`: Unique email
- `password_hash`: Hashed password
- `first_name`, `last_name`: User names
- `age`: User age
- `income`: Monthly income
- `created_at`: Account creation date

### Transaction
- `id`: Primary key
- `user_id`: Foreign key to User
- `amount`: Transaction amount
- `category`: Transaction category
- `description`: Transaction description
- `date`: Transaction date
- `transaction_type`: 'income' or 'expense'

### FinancialGoal
- `id`: Primary key
- `user_id`: Foreign key to User
- `title`: Goal title
- `description`: Goal description
- `target_amount`: Target amount
- `current_amount`: Current saved amount
- `target_date`: Target completion date
- `priority`: 'low', 'medium', 'high'
- `status`: 'active', 'completed', 'paused'

### Budget
- `id`: Primary key
- `user_id`: Foreign key to User
- `category`: Budget category
- `amount`: Budget amount
- `month`: Budget month (YYYY-MM)
- `description`: Budget description

## Auto-categorization

The system automatically categorizes transactions based on description keywords:

- **Food & Dining**: restaurant, food, dining, meal, lunch, dinner, breakfast, cafe, pizza, burger
- **Transportation**: uber, lyft, taxi, gas, fuel, parking, metro, bus, train, transport
- **Shopping**: amazon, walmart, target, mall, store, shop, purchase, buy
- **Entertainment**: movie, theater, concert, show, game, entertainment, fun
- **Healthcare**: doctor, hospital, pharmacy, medical, health, dental, vision
- **Utilities**: electricity, water, gas, internet, phone, utility, bill
- **Rent**: rent, lease, apartment, house, accommodation
- **Insurance**: insurance, premium, coverage
- **Education**: school, college, university, course, education, tuition
- **Salary**: salary, income, paycheck, wage, earnings
- **Investment**: investment, stock, bond, mutual fund, dividend
- **Gifts**: gift, donation, charity, present

## Financial Health Score Calculation

The financial health score (0-100) is calculated based on:

1. **Savings Rate** (40%): Percentage of income saved
2. **Expense Ratio** (30%): Expenses relative to income
3. **Debt Ratio** (20%): Debt payments relative to income
4. **Emergency Fund** (10%): Months of expenses covered

Score levels:
- 80-100: Excellent
- 60-79: Good
- 40-59: Fair
- 0-39: Poor 