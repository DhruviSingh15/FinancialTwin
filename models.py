from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # null for global categories
    name = db.Column(db.String(50), nullable=False)
    icon = db.Column(db.String(50))  # optional, for UI
    color = db.Column(db.String(20))  # optional, for UI
    is_custom = db.Column(db.Boolean, default=False)
    is_tax_deductible = db.Column(db.Boolean, default=False)  # For tax preparation
    transactions = db.relationship('Transaction', backref='category_obj', lazy=True)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Profile fields
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    age = db.Column(db.Integer)
    income = db.Column(db.Float)
    currency = db.Column(db.String(3), default='USD')  # Multi-currency support
    emergency_fund_target = db.Column(db.Float, default=0.0)  # Emergency fund target
    
    # Relationships
    financial_goals = db.relationship('FinancialGoal', backref='user', lazy=True)
    transactions = db.relationship('Transaction', backref='user', lazy=True)
    budgets = db.relationship('Budget', backref='user', lazy=True)
    categories = db.relationship('Category', backref='user', lazy=True)
    investments = db.relationship('Investment', backref='user', lazy=True)
    bills = db.relationship('Bill', backref='user', lazy=True)
    expense_splits = db.relationship('ExpenseSplit', backref='user', lazy=True)
    milestones = db.relationship('FinancialMilestone', backref='user', lazy=True)
    receipts = db.relationship('Receipt', backref='user', lazy=True)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True)
    description = db.Column(db.String(200))
    date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    transaction_type = db.Column(db.String(20), default='expense')  # 'income' or 'expense'
    currency = db.Column(db.String(3), default='USD')  # Multi-currency support
    
    # Recurring fields
    is_recurring = db.Column(db.Boolean, default=False)
    recurrence_type = db.Column(db.String(20))  # 'monthly', 'weekly', 'yearly', etc.
    next_occurrence = db.Column(db.DateTime)
    
    # Tax and receipt fields
    is_tax_deductible = db.Column(db.Boolean, default=False)
    receipt_id = db.Column(db.Integer, db.ForeignKey('receipt.id'), nullable=True)
    
    # Expense splitting
    expense_split_id = db.Column(db.Integer, db.ForeignKey('expense_split.id'), nullable=True)

class FinancialGoal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    target_amount = db.Column(db.Float, nullable=False)
    current_amount = db.Column(db.Float, default=0.0)
    target_date = db.Column(db.Date, nullable=False)
    priority = db.Column(db.String(20), default='medium')  # 'low', 'medium', 'high'
    status = db.Column(db.String(20), default='active')  # 'active', 'completed', 'paused'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    contributions = db.relationship('GoalContribution', backref='goal', lazy=True, cascade='all, delete-orphan')

class GoalContribution(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(db.Integer, db.ForeignKey('financial_goal.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date())
    note = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    month = db.Column(db.String(7), nullable=False)  # Format: YYYY-MM
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# New Models for Additional Features

class Investment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)  # 'stock', 'mutual_fund', 'etf', 'bond', 'crypto', etc.
    symbol = db.Column(db.String(20))  # Stock symbol or ticker
    quantity = db.Column(db.Float, nullable=False)
    purchase_price = db.Column(db.Float, nullable=False)
    current_price = db.Column(db.Float)
    purchase_date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Bill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    frequency = db.Column(db.String(20), default='monthly')  # 'weekly', 'monthly', 'quarterly', 'yearly'
    category = db.Column(db.String(50))
    description = db.Column(db.Text)
    is_paid = db.Column(db.Boolean, default=False)
    reminder_days = db.Column(db.Integer, default=3)  # Days before due date to send reminder
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_paid_date = db.Column(db.Date)

class ExpenseSplit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='active')  # 'active', 'settled'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    participants = db.relationship('ExpenseSplitParticipant', backref='expense_split', lazy=True, cascade='all, delete-orphan')

class ExpenseSplitParticipant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    expense_split_id = db.Column(db.Integer, db.ForeignKey('expense_split.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    amount_owed = db.Column(db.Float, nullable=False)
    amount_paid = db.Column(db.Float, default=0.0)
    is_settled = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class FinancialMilestone(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    target_amount = db.Column(db.Float, nullable=False)
    achieved_amount = db.Column(db.Float, default=0.0)
    target_date = db.Column(db.Date)
    achieved_date = db.Column(db.Date)
    category = db.Column(db.String(50))  # 'savings', 'investment', 'debt_payoff', etc.
    is_achieved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Receipt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    amount = db.Column(db.Float)
    category = db.Column(db.String(50))
    merchant = db.Column(db.String(100))
    date = db.Column(db.Date)
    ocr_text = db.Column(db.Text)  # Extracted text from OCR
    is_processed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow) 