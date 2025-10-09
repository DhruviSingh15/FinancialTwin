from flask import Flask, request, jsonify, redirect, url_for, session, render_template, flash, send_file, Response
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from statsmodels.tsa.arima.model import ARIMA
import json
import os
from dotenv import load_dotenv
import re
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io
import base64
from calendar_routes import calendar_bp
import csv
import requests
from sqlalchemy import and_
from ai_services import analyze_text_nlp, analyze_receipt_vision, send_to_dialogflow, predict_with_vertex, detect_anomaly_vertex
import uuid
try:
    import pytesseract
    from PIL import Image
except ImportError:
    pytesseract = None
    Image = None

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///financial_twin.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')

# Import models first to get the db instance
from models import db, User, Transaction, FinancialGoal, Budget, GoalContribution, Receipt

# Initialize extensions
db.init_app(app)
jwt = JWTManager(app)
bcrypt = Bcrypt(app)
CORS(app)

# Add min function to template context
app.jinja_env.globals.update(min=min)

# Import and register blueprints
from auth_routes import auth_bp
from transaction_routes import transaction_bp
from dashboard_routes import dashboard_bp
from goals_routes import goals_bp
from budget_routes import budget_bp
from bill_routes import bill_bp
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(transaction_bp, url_prefix='/api/transactions')
app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
app.register_blueprint(goals_bp, url_prefix='/api/goals')
app.register_blueprint(budget_bp, url_prefix='/api/budgets')
app.register_blueprint(bill_bp, url_prefix='/api')
app.register_blueprint(calendar_bp)

# Auto-categorization logic
CATEGORY_KEYWORDS = {
    'Food & Dining': ['restaurant', 'food', 'dining', 'meal', 'lunch', 'dinner', 'breakfast', 'cafe', 'pizza', 'burger'],
    'Transportation': ['uber', 'lyft', 'taxi', 'gas', 'fuel', 'parking', 'metro', 'bus', 'train', 'transport'],
    'Shopping': ['amazon', 'walmart', 'target', 'mall', 'store', 'shop', 'purchase', 'buy'],
    'Entertainment': ['movie', 'theater', 'concert', 'show', 'game', 'entertainment', 'fun'],
    'Healthcare': ['doctor', 'hospital', 'pharmacy', 'medical', 'health', 'dental', 'vision'],
    'Utilities': ['electricity', 'water', 'gas', 'internet', 'phone', 'utility', 'bill'],
    'Rent': ['rent', 'lease', 'apartment', 'house', 'accommodation'],
    'Insurance': ['insurance', 'premium', 'coverage'],
    'Education': ['school', 'college', 'university', 'course', 'education', 'tuition'],
    'Salary': ['salary', 'income', 'paycheck', 'wage', 'earnings'],
    'Investment': ['investment', 'stock', 'bond', 'mutual fund', 'dividend'],
    'Gifts': ['gift', 'donation', 'charity', 'present']
}

def auto_categorize_transaction(description):
    """Auto-categorize transaction based on description"""
    if not description:
        return 'Other'
    
    description_lower = description.lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in description_lower:
                return category
    
    return 'Other'

# Financial Health Score calculation
def calculate_financial_health_score(user_id):
    """Calculate financial health score (0-100)"""
    user = User.query.get(user_id)
    
    # Get recent transactions (last 6 months)
    six_months_ago = datetime.now() - timedelta(days=180)
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= six_months_ago
    ).all()
    
    if not transactions:
        return 50  # Neutral score if no data
    
    income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    
    if income == 0:
        return 0
    
    # Calculate metrics
    savings_rate = (income - expenses) / income * 100
    expense_income_ratio = expenses / income
    
    # Score components (0-100 each)
    savings_score = min(100, max(0, savings_rate * 2))  # 50% savings = 100 points
    expense_ratio_score = max(0, 100 - (expense_income_ratio * 100))  # Lower ratio = higher score
    
    # Average the scores
    health_score = (savings_score + expense_ratio_score) / 2
    
    return round(health_score, 1)

# Forecasting with ARIMA
def generate_forecast(user_id, months=6):
    """Generate expense forecast using ARIMA model"""
    # Get historical monthly expenses
    monthly_expenses = []
    for i in range(12):  # Last 12 months
        date = datetime.now() - timedelta(days=30*i)
        month_start = date.replace(day=1)
        if date.month == 12:
            month_end = date.replace(year=date.year+1, month=1, day=1)
        else:
            month_end = date.replace(month=date.month+1, day=1)
        
        expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.date >= month_start,
            Transaction.date < month_end,
            Transaction.transaction_type == 'expense'
        ).scalar() or 0
        
        monthly_expenses.append(expenses)
    
    monthly_expenses.reverse()  # Oldest to newest
    
    if len(monthly_expenses) < 3:
        return [monthly_expenses[-1]] * months if monthly_expenses else [0] * months
    
    try:
        # Fit ARIMA model
        model = ARIMA(monthly_expenses, order=(1, 1, 1))
        model_fit = model.fit()
        
        # Forecast
        forecast = model_fit.forecast(steps=months)
        return [max(0, round(x, 2)) for x in forecast]
    except:
        # Fallback to simple average
        avg_expense = sum(monthly_expenses) / len(monthly_expenses)
        return [avg_expense] * months

# AI Chat Assistant
def process_chat_query(user_id, query):
    """Process natural language queries about finances"""
    query_lower = query.lower()
    
    # Get user's financial data
    user = User.query.get(user_id)
    transactions = Transaction.query.filter_by(user_id=user_id).all()
    goals = FinancialGoal.query.filter_by(user_id=user_id).all()
    
    # Calculate basic metrics
    total_income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    total_expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    total_savings = total_income - total_expenses
    
    # Pattern matching for common questions
    if 'savings' in query_lower and 'track' in query_lower:
        if goals:
            goal = goals[0]  # Assume primary goal
            progress = (goal.current_amount / goal.target_amount * 100) if goal.target_amount > 0 else 0
            return f"You have saved ₹{goal.current_amount:.2f} out of ₹{goal.target_amount:.2f} ({progress:.1f}% progress)."
        else:
            return f"You have saved ₹{total_savings:.2f} so far. Consider setting a financial goal to track your progress better."
    
    elif 'spending' in query_lower and 'month' in query_lower:
        current_month = datetime.now().replace(day=1)
        month_expenses = sum(t.amount for t in transactions 
                           if t.transaction_type == 'expense' and t.date >= current_month)
        return f"Your spending this month is ₹{month_expenses:.2f}."
    
    elif 'income' in query_lower:
        return f"Your total income is ₹{total_income:.2f}."
    
    elif 'expenses' in query_lower:
        return f"Your total expenses are ₹{total_expenses:.2f}."
    
    elif 'budget' in query_lower:
        return "You can set monthly budgets for different categories to better control your spending."
    
    else:
        return "I can help you with questions about your savings, spending, income, expenses, and budget. Try asking about your financial progress or current month's spending."

# Routes for missing features

@app.route('/api/health-score', methods=['GET'])
@jwt_required()
def get_health_score():
    """Get financial health score"""
    user_id = get_jwt_identity()
    score = calculate_financial_health_score(user_id)
    
    # Get insights based on score
    if score >= 80:
        insight = "Excellent financial health! Keep up the great work."
        level = "excellent"
    elif score >= 60:
        insight = "Good financial health. Consider increasing your savings rate."
        level = "good"
    elif score >= 40:
        insight = "Fair financial health. Focus on reducing expenses and increasing savings."
        level = "fair"
    else:
        insight = "Poor financial health. Consider creating a budget and reducing expenses."
        level = "poor"
    
    return jsonify({
        'score': score,
        'level': level,
        'insight': insight
    })

@app.route('/api/forecast', methods=['GET'])
@jwt_required()
def get_forecast():
    """Get expense forecast"""
    user_id = get_jwt_identity()
    months = request.args.get('months', 6, type=int)
    
    forecast = generate_forecast(user_id, months)
    
    # Generate forecast dates
    forecast_dates = []
    for i in range(months):
        date = datetime.now() + timedelta(days=30*i)
        forecast_dates.append(date.strftime('%Y-%m'))
    
    return jsonify({
        'forecast': forecast,
        'dates': forecast_dates
    })

@app.route('/api/simulate', methods=['POST'])
@jwt_required()
def simulate_scenario():
    """Simulate financial scenario with spending adjustments"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    # Get current financial data
    user = User.query.get(user_id)
    goals = FinancialGoal.query.filter_by(user_id=user_id).all()
    
    if not goals:
        return jsonify({'error': 'No financial goals found'}), 400
    
    goal = goals[0]  # Assume primary goal
    
    # Get current monthly spending by category
    current_month = datetime.now().replace(day=1)
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= current_month,
        Transaction.transaction_type == 'expense'
    ).all()
    
    category_spending = {}
    for t in transactions:
        category_spending[t.category] = category_spending.get(t.category, 0) + t.amount
    
    # Apply adjustments
    adjustments = data.get('adjustments', {})
    new_category_spending = category_spending.copy()
    
    for category, adjustment in adjustments.items():
        if category in new_category_spending:
            new_category_spending[category] += adjustment
    
    # Calculate new monthly savings
    current_monthly_expenses = sum(category_spending.values())
    new_monthly_expenses = sum(new_category_spending.values())
    monthly_savings_increase = current_monthly_expenses - new_monthly_expenses
    
    # Calculate new goal timeline
    remaining_amount = goal.target_amount - goal.current_amount
    if monthly_savings_increase > 0:
        current_months_to_goal = remaining_amount / (user.income - current_monthly_expenses) if user.income else 0
        new_months_to_goal = remaining_amount / (user.income - new_monthly_expenses) if user.income else 0
        months_saved = max(0, current_months_to_goal - new_months_to_goal)
    else:
        months_saved = 0
    
    return jsonify({
        'current_monthly_expenses': current_monthly_expenses,
        'new_monthly_expenses': new_monthly_expenses,
        'monthly_savings_increase': monthly_savings_increase,
        'months_saved_to_goal': months_saved,
        'category_adjustments': adjustments
    })

@app.route('/api/chat', methods=['POST'])
@jwt_required()
def chat_assistant():
    """AI chat assistant for financial queries"""
    user_id = get_jwt_identity()
    data = request.get_json()
    query = data.get('query', '')
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    response = process_chat_query(user_id, query)
    
    return jsonify({
        'response': response,
        'query': query
    })

@app.route('/api/reports/monthly', methods=['GET'])
@jwt_required()
def generate_monthly_report():
    """Generate monthly financial report as PDF"""
    user_id = get_jwt_identity()
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    
    user = User.query.get(user_id)
    
    # Get monthly data
    start_date = datetime.strptime(month + '-01', '%Y-%m-%d')
    if month.split('-')[1] == '12':
        end_date = datetime.strptime(f"{month.split('-')[0]}-01-01", '%Y-%m-%d') + timedelta(days=365)
    else:
        end_date = datetime.strptime(f"{month.split('-')[0]}-{int(month.split('-')[1])+1:02d}-01", '%Y-%m-%d')
    
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= start_date,
        Transaction.date < end_date
    ).all()
    
    income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    savings = income - expenses
    
    # Category breakdown
    category_expenses = {}
    for t in transactions:
        if t.transaction_type == 'expense':
            category_expenses[t.category] = category_expenses.get(t.category, 0) + t.amount
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph(f"Monthly Financial Report - {month}", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Summary
    summary_data = [
        ['Metric', 'Amount (₹)'],
        ['Total Income', f'{income:.2f}'],
        ['Total Expenses', f'{expenses:.2f}'],
        ['Net Savings', f'{savings:.2f}'],
        ['Savings Rate', f'{(savings/income*100):.1f}%' if income > 0 else '0%']
    ]
    
    summary_table = Table(summary_data)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(summary_table)
    story.append(Spacer(1, 12))
    
    # Category breakdown
    if category_expenses:
        category_data = [['Category', 'Amount (₹)']]
        for category, amount in category_expenses.items():
            category_data.append([category, f'{amount:.2f}'])
        
        category_table = Table(category_data)
        category_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(Paragraph("Expense Breakdown by Category", styles['Heading2']))
        story.append(category_table)
    
    doc.build(story)
    buffer.seek(0)
    
    # Convert to base64 for API response
    pdf_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return jsonify({
        'pdf_base64': pdf_base64,
        'filename': f'financial_report_{month}.pdf'
    })

@app.route('/api/insights', methods=['GET'])
@jwt_required()
def get_insights():
    """Get personalized financial insights and alerts"""
    user_id = get_jwt_identity()
    insights = []
    
    # Get current month data
    current_month = datetime.now().replace(day=1)
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= current_month
    ).all()
    
    income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    
    # Spending pattern insights
    if expenses > income * 0.9:
        insights.append({
            'type': 'warning',
            'message': 'Your expenses are very high relative to income. Consider reducing spending.',
            'severity': 'high'
        })
    
    # Category spending insights
    category_expenses = {}
    for t in transactions:
        if t.transaction_type == 'expense':
            category_expenses[t.category] = category_expenses.get(t.category, 0) + t.amount
    
    if category_expenses:
        max_category = max(category_expenses, key=category_expenses.get)
        max_amount = category_expenses[max_category]
        
        if max_amount > expenses * 0.4:
            insights.append({
                'type': 'insight',
                'message': f'Your highest spending category is {max_category} (₹{max_amount:.2f}). Consider if this aligns with your priorities.',
                'severity': 'medium'
            })
    
    # Goal progress insights
    goals = FinancialGoal.query.filter_by(user_id=user_id).all()
    for goal in goals:
        progress = (goal.current_amount / goal.target_amount * 100) if goal.target_amount > 0 else 0
        days_remaining = (goal.deadline - datetime.now()).days
        
        if days_remaining > 0:
            required_monthly_savings = (goal.target_amount - goal.current_amount) / (days_remaining / 30)
            
            if required_monthly_savings > (income - expenses):
                insights.append({
                    'type': 'alert',
                    'message': f'You need to save ₹{required_monthly_savings:.2f} monthly to reach your goal "{goal.name}".',
                    'severity': 'high'
                })
    
    return jsonify(insights)

# Web page routes (separate from API routes)
@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        data = request.form
        user = User.query.filter_by(username=data['username']).first()
        
        if user and bcrypt.check_password_hash(user.password_hash, data['password']):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('dashboard_page'))
        
        flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register_page():
    if request.method == 'POST':
        data = request.form
        
        if User.query.filter_by(username=data['username']).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=data['email']).first():
            flash('Email already exists', 'error')
            return render_template('register.html')
        
        password_hash = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        
        user = User(
            username=data['username'],
            email=data['email'],
            password_hash=password_hash,
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            age=data.get('age'),
            income=data.get('income')
        )
        
        db.session.add(user)
        db.session.commit()
        
        session['user_id'] = user.id
        session['username'] = user.username
        flash('Registration successful!', 'success')
        return redirect(url_for('dashboard_page'))
    
    return render_template('register.html')

@app.route('/dashboard')
def dashboard_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    
    # Get dashboard data
    now = datetime.now()
    start_date = now.replace(day=1)
    
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= start_date
    ).all()
    
    income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    savings = income - expenses
    savings_rate = (savings / income * 100) if income > 0 else 0
    
    # Calculate health score
    health_score_value = calculate_financial_health_score(user_id)
    
    # Get health score insight
    if health_score_value >= 80:
        insight = "Excellent financial health! Keep up the great work."
        level = "excellent"
    elif health_score_value >= 60:
        insight = "Good financial health. Consider increasing your savings rate."
        level = "good"
    elif health_score_value >= 40:
        insight = "Fair financial health. Focus on reducing expenses and increasing savings."
        level = "fair"
    else:
        insight = "Poor financial health. Consider creating a budget and reducing expenses."
        level = "poor"
    
    health_score = {
        'score': health_score_value,
        'level': level,
        'insight': insight
    }
    
    # Get insights
    insights = []
    if expenses > income * 0.9:
        insights.append({
            'type': 'warning',
            'message': 'Your expenses are very high relative to income. Consider reducing spending.'
        })
    
    # Category spending insights
    category_expenses = {}
    for t in transactions:
        if t.transaction_type == 'expense':
            category_expenses[t.category] = category_expenses.get(t.category, 0) + t.amount
    
    if category_expenses:
        max_category = max(category_expenses, key=category_expenses.get)
        max_amount = category_expenses[max_category]
        
        if max_amount > expenses * 0.4:
            insights.append({
                'type': 'insight',
                'message': f'Your highest spending category is {max_category} (₹{max_amount:.2f}). Consider if this aligns with your priorities.'
            })
    
    # Get recent transactions
    recent_transactions = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.date.desc()).limit(5).all()
    
    # Calculate category data for charts
    category_expenses = {}
    for t in transactions:
        if t.transaction_type == 'expense':
            category_expenses[t.category] = category_expenses.get(t.category, 0) + t.amount
    
    # Prepare chart data
    category_data = {
        'labels': list(category_expenses.keys()),
        'values': list(category_expenses.values())
    }
    
    # Monthly trends data (last 6 months)
    trends_data = {'labels': [], 'income': [], 'expenses': []}
    for i in range(6):
        date = now - timedelta(days=30*i)
        month_start = date.replace(day=1)
        if date.month == 12:
            month_end = date.replace(year=date.year+1, month=1, day=1)
        else:
            month_end = date.replace(month=date.month+1, day=1)
        
        month_transactions = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.date >= month_start,
            Transaction.date < month_end
        ).all()
        
        month_income = sum(t.amount for t in month_transactions if t.transaction_type == 'income')
        month_expenses = sum(t.amount for t in month_transactions if t.transaction_type == 'expense')
        
        trends_data['labels'].insert(0, date.strftime('%b %Y'))
        trends_data['income'].insert(0, month_income)
        trends_data['expenses'].insert(0, month_expenses)
    
    dashboard_data = {
        'income': income,
        'expenses': expenses,
        'savings': savings,
        'savings_rate': savings_rate
    }
    
    return render_template('dashboard.html', 
                         dashboard_data=dashboard_data,
                         health_score=health_score,
                         insights=insights,
                         recent_transactions=recent_transactions,
                         category_data=category_data,
                         trends_data=trends_data)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login_page'))

@app.route('/')
def root():
    if 'user_id' in session:
        return redirect(url_for('dashboard_page'))
    return render_template('home.html')

@app.route('/test-setup')
def test_setup():
    """Create a test user and sample data for demonstration"""
    # Check if test user already exists
    test_user = User.query.filter_by(username='demo').first()
    if test_user:
        return jsonify({'message': 'Test user already exists', 'username': 'demo', 'password': 'demo123'})
    
    # Create test user
    password_hash = bcrypt.generate_password_hash('demo123').decode('utf-8')
    test_user = User(
        username='demo',
        email='demo@financialtwin.com',
        password_hash=password_hash,
        first_name='Demo',
        last_name='User',
        age=25,
        income=50000
    )
    
    db.session.add(test_user)
    db.session.commit()
    
    # Add sample transactions
    sample_transactions = [
        {'amount': 50000, 'category': 'Salary', 'description': 'Monthly Salary', 'transaction_type': 'income', 'date': datetime.now()},
        {'amount': 1500, 'category': 'Food & Dining', 'description': 'Grocery Shopping', 'transaction_type': 'expense', 'date': datetime.now() - timedelta(days=1)},
        {'amount': 800, 'category': 'Transportation', 'description': 'Fuel', 'transaction_type': 'expense', 'date': datetime.now() - timedelta(days=2)},
        {'amount': 2000, 'category': 'Shopping', 'description': 'Online Purchase', 'transaction_type': 'expense', 'date': datetime.now() - timedelta(days=3)},
        {'amount': 500, 'category': 'Entertainment', 'description': 'Movie Tickets', 'transaction_type': 'expense', 'date': datetime.now() - timedelta(days=4)},
    ]
    
    for trans_data in sample_transactions:
        transaction = Transaction(
            user_id=test_user.id,
            amount=trans_data['amount'],
            category=trans_data['category'],
            description=trans_data['description'],
            date=trans_data['date'],
            transaction_type=trans_data['transaction_type']
        )
        db.session.add(transaction)
    
    db.session.commit()
    
    return jsonify({
        'message': 'Test user created successfully',
        'username': 'demo',
        'password': 'demo123',
        'transactions_added': len(sample_transactions)
    })

@app.route('/add-transaction', methods=['POST'])
def add_transaction_web():
    """Add transaction from web interface"""
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    data = request.form
    
    try:
        # Auto-categorize if category not provided
        category = data.get('category')
        if not category and data.get('description'):
            # Use Google NLP for smart auto-categorization
            nlp_response = analyze_text_nlp(data['description'])
            if hasattr(nlp_response, 'categories') and nlp_response.categories:
                # Use the first returned category name as the suggestion
                category = nlp_response.categories[0].name.split('/')[-1]
            else:
                # Fallback to rule-based
                category = auto_categorize_transaction(data['description'])
        
        transaction = Transaction(
            user_id=user_id,
            amount=float(data['amount']),
            category=category or 'Other',
            description=data.get('description', ''),
            date=datetime.strptime(data['date'], '%Y-%m-%d'),
            transaction_type=data.get('type', 'expense')
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        flash('Transaction added successfully!', 'success')
        return redirect(url_for('dashboard_page'))
        
    except Exception as e:
        flash(f'Error adding transaction: {str(e)}', 'error')
        return redirect(url_for('dashboard_page'))

@app.route('/transactions')
def transactions_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Get filter parameters
    category = request.args.get('category')
    transaction_type = request.args.get('type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Build query
    query = Transaction.query.filter_by(user_id=user_id)
    
    if category:
        query = query.filter_by(category=category)
    
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    
    if start_date:
        query = query.filter(Transaction.date >= datetime.strptime(start_date, '%Y-%m-%d'))
    
    if end_date:
        query = query.filter(Transaction.date <= datetime.strptime(end_date, '%Y-%m-%d'))
    
    # Get paginated results
    pagination = query.order_by(Transaction.date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    transactions = pagination.items
    
    # Calculate summary
    all_transactions = Transaction.query.filter_by(user_id=user_id).all()
    total_income = sum(t.amount for t in all_transactions if t.transaction_type == 'income')
    total_expenses = sum(t.amount for t in all_transactions if t.transaction_type == 'expense')
    
    summary = {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'net_savings': total_income - total_expenses,
        'total_count': len(all_transactions)
    }
    
    # Currency symbol mapping
    currency_symbols = {
        'USD': '$', 'EUR': '€', 'INR': '₹', 'GBP': '£', 'JPY': '¥',
        'AUD': 'A$', 'CAD': 'C$', 'SGD': 'S$', 'CNY': '¥', 'ZAR': 'R'
    }
    currency_symbol = currency_symbols.get(user.currency, user.currency)
    
    return render_template('transactions.html',
                         transactions=transactions,
                         pagination=pagination,
                         summary=summary,
                         currency_symbol=currency_symbol)

@app.route('/goals')
def goals_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    
    # Get all goals for the user
    goals = FinancialGoal.query.filter_by(user_id=user_id).order_by(FinancialGoal.target_date.asc()).all()
    
    # Calculate progress for each goal
    for goal in goals:
        if goal.target_amount > 0:
            goal.progress_percentage = min(100, (goal.current_amount / goal.target_amount) * 100)
        else:
            goal.progress_percentage = 0
        
        # Calculate monthly contribution needed
        if goal.status == 'active':
            months_remaining = max(1, (goal.target_date - datetime.now().date()).days / 30)
            goal.monthly_contribution = max(0, (goal.target_amount - goal.current_amount) / months_remaining)
        else:
            goal.monthly_contribution = 0
    
    # Calculate summary
    active_goals = [g for g in goals if g.status == 'active']
    completed_goals = [g for g in goals if g.status == 'completed']
    
    summary = {
        'active_count': len(active_goals),
        'completed_count': len(completed_goals),
        'total_saved': sum(g.current_amount for g in goals),
        'total_target': sum(g.target_amount for g in goals)
    }
    
    return render_template('goals.html', goals=goals, summary=summary)

@app.route('/add-goal', methods=['POST'])
def add_goal_web():
    """Add financial goal from web interface"""
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    data = request.form
    
    try:
        goal = FinancialGoal(
            user_id=user_id,
            title=data['title'],
            description=data.get('description', ''),
            target_amount=float(data['target_amount']),
            current_amount=float(data.get('current_amount', 0)),
            target_date=datetime.strptime(data['target_date'], '%Y-%m-%d').date(),
            priority=data.get('priority', 'medium'),
            status='active'
        )
        
        db.session.add(goal)
        db.session.commit()
        
        flash('Goal added successfully!', 'success')
        return redirect(url_for('goals_page'))
        
    except Exception as e:
        flash(f'Error adding goal: {str(e)}', 'error')
        return redirect(url_for('goals_page'))

@app.route('/add-contribution', methods=['POST'])
def add_contribution_web():
    """Add contribution to a goal from web interface"""
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    data = request.form
    
    try:
        goal_id = int(data['goal_id'])
        goal = FinancialGoal.query.filter_by(id=goal_id, user_id=user_id).first()
        
        if not goal:
            flash('Goal not found', 'error')
            return redirect(url_for('goals_page'))
        
        contribution_amount = float(data['amount'])
        goal.current_amount += contribution_amount
        
        # Check if goal is completed
        if goal.current_amount >= goal.target_amount:
            goal.status = 'completed'
            goal.current_amount = goal.target_amount  # Don't exceed target
        
        # Add contribution record
        contribution = GoalContribution(
            goal_id=goal_id,
            amount=contribution_amount,
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            note=data.get('note', '')
        )
        
        db.session.add(contribution)
        db.session.commit()
        
        flash(f'Contribution of ₹{contribution_amount:,.0f} added successfully!', 'success')
        return redirect(url_for('goals_page'))
        
    except Exception as e:
        flash(f'Error adding contribution: {str(e)}', 'error')
        return redirect(url_for('goals_page'))

@app.route('/budgets')
def budgets_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    # Get selected month (default to current month)
    selected_month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    
    # Get budgets for the selected month
    budgets = Budget.query.filter_by(user_id=user_id, month=selected_month).all()
    
    # Calculate spent amounts and progress for each budget
    for budget in budgets:
        # Get transactions for this category in the selected month
        start_date = datetime.strptime(f"{selected_month}-01", '%Y-%m-%d')
        if selected_month.split('-')[1] == '12':
            end_date = datetime.strptime(f"{selected_month.split('-')[0]}-12-31", '%Y-%m-%d')
        else:
            next_month = datetime.strptime(f"{selected_month}-01", '%Y-%m-%d').replace(month=int(selected_month.split('-')[1]) + 1)
            end_date = next_month - timedelta(days=1)
        
        transactions = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.category == budget.category,
            Transaction.transaction_type == 'expense',
            Transaction.date >= start_date,
            Transaction.date <= end_date
        ).all()
        
        budget.spent = sum(t.amount for t in transactions)
        budget.remaining = budget.amount - budget.spent
        budget.progress_percentage = (budget.spent / budget.amount * 100) if budget.amount > 0 else 0
    
    # Calculate summary
    total_budget = sum(b.amount for b in budgets)
    total_spent = sum(b.spent for b in budgets)
    remaining = total_budget - total_spent
    progress_percentage = (total_spent / total_budget * 100) if total_budget > 0 else 0
    
    summary = {
        'total_budget': total_budget,
        'total_spent': total_spent,
        'remaining': remaining,
        'progress_percentage': progress_percentage
    }
    
    # Currency symbol mapping
    currency_symbols = {
        'USD': '$', 'EUR': '€', 'INR': '₹', 'GBP': '£', 'JPY': '¥',
        'AUD': 'A$', 'CAD': 'C$', 'SGD': 'S$', 'CNY': '¥', 'ZAR': 'R'
    }
    currency_symbol = currency_symbols.get(user.currency, user.currency)
    
    return render_template('budgets.html', budgets=budgets, summary=summary, selected_month=selected_month, currency_symbol=currency_symbol)

@app.route('/add-budget', methods=['POST'])
def add_budget_web():
    """Add budget from web interface"""
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    data = request.form
    
    try:
        # Check if budget already exists for this category and month
        existing_budget = Budget.query.filter_by(
            user_id=user_id,
            category=data['category'],
            month=data['month']
        ).first()
        
        if existing_budget:
            flash(f'Budget for {data["category"]} in {data["month"]} already exists!', 'error')
            return redirect(url_for('budgets_page', month=data['month']))
        
        budget = Budget(
            user_id=user_id,
            category=data['category'],
            amount=float(data['amount']),
            month=data['month'],
            description=data.get('description', '')
        )
        
        db.session.add(budget)
        db.session.commit()
        
        flash('Budget added successfully!', 'success')
        return redirect(url_for('budgets_page', month=data['month']))
        
    except Exception as e:
        flash(f'Error adding budget: {str(e)}', 'error')
        return redirect(url_for('budgets_page'))

@app.route('/reports')
def reports_page():
    """Generate comprehensive financial reports"""
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    period = request.args.get('period', 'current_month')
    
    # Calculate date range based on period
    now = datetime.now()
    if period == 'current_month':
        start_date = now.replace(day=1)
        end_date = now
    elif period == 'last_month':
        if now.month == 1:
            start_date = now.replace(year=now.year-1, month=12, day=1)
        else:
            start_date = now.replace(month=now.month-1, day=1)
        end_date = start_date.replace(day=28) + timedelta(days=4)
        end_date = end_date.replace(day=1) - timedelta(days=1)
    elif period == 'last_3_months':
        start_date = now - timedelta(days=90)
        end_date = now
    elif period == 'last_6_months':
        start_date = now - timedelta(days=180)
        end_date = now
    elif period == 'this_year':
        start_date = now.replace(month=1, day=1)
        end_date = now
    else:
        start_date = now.replace(day=1)
        end_date = now
    
    # Get transactions for the period
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= start_date,
        Transaction.date <= end_date
    ).all()
    
    # Calculate summary
    total_income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    total_expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    net_savings = total_income - total_expenses
    savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0
    
    summary = {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'net_savings': net_savings,
        'savings_rate': savings_rate
    }
    
    # Calculate health score
    health_score = calculate_financial_health_score(user_id)
    
    # Health level and insight
    if health_score >= 80:
        health_level = 'excellent'
        health_insight = 'Excellent financial health! Keep up the great work.'
    elif health_score >= 60:
        health_level = 'good'
        health_insight = 'Good financial health. Consider increasing your savings rate.'
    elif health_score >= 40:
        health_level = 'fair'
        health_insight = 'Fair financial health. Focus on reducing expenses and increasing savings.'
    else:
        health_level = 'poor'
        health_insight = 'Poor financial health. Consider creating a budget and reducing expenses.'
    
    # Top spending categories
    expense_transactions = [t for t in transactions if t.transaction_type == 'expense']
    category_totals = {}
    for transaction in expense_transactions:
        category = transaction.category
        category_totals[category] = category_totals.get(category, 0) + transaction.amount
    
    top_categories = []
    for category, amount in sorted(category_totals.items(), key=lambda x: x[1], reverse=True)[:5]:
        percentage = (amount / total_expenses * 100) if total_expenses > 0 else 0
        top_categories.append({
            'name': category,
            'amount': amount,
            'percentage': percentage
        })
    
    # Large transactions (top 5 by amount)
    large_transactions = sorted(expense_transactions, key=lambda x: x.amount, reverse=True)[:5]
    
    # Budget performance for current month
    current_month = now.strftime('%Y-%m')
    budgets = Budget.query.filter_by(user_id=user_id, month=current_month).all()
    budget_performance = []
    
    for budget in budgets:
        # Calculate spent amount for this budget
        budget_start = datetime.strptime(f"{current_month}-01", '%Y-%m-%d')
        if current_month.split('-')[1] == '12':
            budget_end = datetime.strptime(f"{current_month.split('-')[0]}-12-31", '%Y-%m-%d')
        else:
            next_month = datetime.strptime(f"{current_month}-01", '%Y-%m-%d').replace(month=int(current_month.split('-')[1]) + 1)
            budget_end = next_month - timedelta(days=1)
        
        budget_transactions = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.category == budget.category,
            Transaction.transaction_type == 'expense',
            Transaction.date >= budget_start,
            Transaction.date <= budget_end
        ).all()
        
        spent = sum(t.amount for t in budget_transactions)
        remaining = budget.amount - spent
        progress_percentage = (spent / budget.amount * 100) if budget.amount > 0 else 0
        
        budget_performance.append({
            'category': budget.category,
            'amount': budget.amount,
            'spent': spent,
            'remaining': remaining,
            'progress_percentage': progress_percentage
        })
    
    # Chart data
    category_data = {
        'labels': [cat['name'] for cat in top_categories],
        'values': [cat['amount'] for cat in top_categories]
    }
    
    # Monthly trends data (last 6 months)
    trends_data = {'labels': [], 'income': [], 'expenses': []}
    for i in range(6):
        date = now - timedelta(days=30*i)
        month_start = date.replace(day=1)
        if date.month == 12:
            month_end = date.replace(year=date.year+1, month=1, day=1)
        else:
            month_end = date.replace(month=date.month+1, day=1)
        
        month_transactions = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.date >= month_start,
            Transaction.date < month_end
        ).all()
        
        month_income = sum(t.amount for t in month_transactions if t.transaction_type == 'income')
        month_expenses = sum(t.amount for t in month_transactions if t.transaction_type == 'expense')
        
        trends_data['labels'].insert(0, date.strftime('%b %Y'))
        trends_data['income'].insert(0, month_income)
        trends_data['expenses'].insert(0, month_expenses)
    
    # Currency symbol mapping
    currency_symbols = {
        'USD': '$', 'EUR': '€', 'INR': '₹', 'GBP': '£', 'JPY': '¥',
        'AUD': 'A$', 'CAD': 'C$', 'SGD': 'S$', 'CNY': '¥', 'ZAR': 'R'
    }
    currency_symbol = currency_symbols.get(user.currency, user.currency)
    
    return render_template('reports.html',
                         summary=summary,
                         health_score=health_score,
                         health_level=health_level,
                         health_insight=health_insight,
                         top_categories=top_categories,
                         large_transactions=large_transactions,
                         budget_performance=budget_performance,
                         category_data=category_data,
                         trends_data=trends_data,
                         period=period,
                         currency_symbol=currency_symbol)

@app.route('/download-report', methods=['GET'])
def download_report_web():
    """Download monthly report from web interface"""
    print("DEBUG: download_report_web called")
    
    if 'user_id' not in session:
        print("DEBUG: No user_id in session")
        flash('Please login first', 'error')
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    print("DEBUG: User ID:", user_id)
    
    try:
        # Get user data
        user = User.query.get(user_id)
        if not user:
            print("DEBUG: User not found")
            flash('User not found', 'error')
            return redirect(url_for('reports_page'))
        
        print("DEBUG: User found:", user.username)
        
        # Get current month transactions
        now = datetime.now()
        start_date = now.replace(day=1)
        end_date = now
        
        print("DEBUG: Date range:", start_date, "to", end_date)
        
        transactions = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.date >= start_date,
            Transaction.date <= end_date
        ).order_by(Transaction.date.desc()).all()
        
        print("DEBUG: Found", len(transactions), "transactions")
        
        # Calculate summary
        total_income = sum(t.amount for t in transactions if t.transaction_type == 'income')
        total_expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
        net_savings = total_income - total_expenses
        
        print("DEBUG: Summary - Income:", total_income, "Expenses:", total_expenses, "Savings:", net_savings)
        
        # Create PDF report
        print("DEBUG: Creating PDF...")
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        
        # Title
        styles = getSampleStyleSheet()
        title = Paragraph(f"Monthly Financial Report - {now.strftime('%B %Y')}", styles['Title'])
        elements.append(title)
        elements.append(Spacer(1, 12))
        
        # Summary
        summary_data = [
            ['Metric', 'Amount'],
            ['Total Income', f'₹{total_income:,.2f}'],
            ['Total Expenses', f'₹{total_expenses:,.2f}'],
            ['Net Savings', f'₹{net_savings:,.2f}'],
            ['Savings Rate', f'{(net_savings/total_income*100):.1f}%' if total_income > 0 else '0%']
        ]
        
        summary_table = Table(summary_data)
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 12))
        
        # Recent transactions
        if transactions:
            elements.append(Paragraph("Recent Transactions", styles['Heading2']))
            elements.append(Spacer(1, 12))
            
            trans_data = [['Date', 'Description', 'Category', 'Amount', 'Type']]
            for transaction in transactions[:20]:  # Last 20 transactions
                trans_data.append([
                    transaction.date.strftime('%Y-%m-%d'),
                    transaction.description,
                    transaction.category,
                    f'₹{transaction.amount:,.2f}',
                    transaction.transaction_type.title()
                ])
            
            trans_table = Table(trans_data)
            trans_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('ALIGN', (3, 1), (3, -1), 'RIGHT'),  # Right align amounts
            ]))
            elements.append(trans_table)
        
        # Build PDF
        print("DEBUG: Building PDF...")
        doc.build(elements)
        buffer.seek(0)
        
        print("DEBUG: PDF built successfully, size:", len(buffer.getvalue()), "bytes")
        
        # Return PDF
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f'financial_report_{now.strftime("%Y_%m")}.pdf',
            mimetype='application/pdf'
        )
        
    except Exception as e:
        print("DEBUG: Error occurred:", str(e))
        import traceback
        traceback.print_exc()
        flash(f'Error generating report: {str(e)}', 'error')
        return redirect(url_for('reports_page'))

@app.route('/get-insights', methods=['GET'])
def get_insights_web():
    """Get financial insights from web interface"""
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']
    
    try:
        # Get user's financial data
        user = User.query.get(user_id)
        transactions = Transaction.query.filter_by(user_id=user_id).all()
        goals = FinancialGoal.query.filter_by(user_id=user_id).all()
        
        # Calculate basic metrics
        total_income = sum(t.amount for t in transactions if t.transaction_type == 'income')
        total_expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
        total_savings = total_income - total_expenses
        
        # Get current month data
        current_month = datetime.now().replace(day=1)
        month_transactions = [t for t in transactions if t.date >= current_month]
        month_income = sum(t.amount for t in month_transactions if t.transaction_type == 'income')
        month_expenses = sum(t.amount for t in month_transactions if t.transaction_type == 'expense')
        
        # Generate insights
        insights = []
        
        # Savings insight
        if total_income > 0:
            savings_rate = (total_savings / total_income) * 100
            if savings_rate >= 20:
                insights.append("Great job! You're saving more than 20% of your income.")
            elif savings_rate >= 10:
                insights.append("Good savings rate. Consider increasing it to 20% for better financial security.")
            else:
                insights.append("Your savings rate is low. Try to save at least 10-20% of your income.")
        
        # Spending insight
        if month_expenses > 0:
            avg_daily_expense = month_expenses / datetime.now().day
            insights.append(f"Your average daily spending this month is ₹{avg_daily_expense:.0f}.")
        
        # Category insight
        if transactions:
            expense_transactions = [t for t in transactions if t.transaction_type == 'expense']
            if expense_transactions:
                category_totals = {}
                for transaction in expense_transactions:
                    category = transaction.category
                    category_totals[category] = category_totals.get(category, 0) + transaction.amount
                
                top_category = max(category_totals.items(), key=lambda x: x[1])
                insights.append(f"Your highest spending category is {top_category[0]} (₹{top_category[1]:,.0f}).")
        
        # Goal insight
        if goals:
            active_goals = [g for g in goals if g.status == 'active']
            if active_goals:
                goal = active_goals[0]  # Assume primary goal
                progress = (goal.current_amount / goal.target_amount * 100) if goal.target_amount > 0 else 0
                insights.append(f"You're {progress:.1f}% towards your {goal.title} goal.")
        
        # Health score insight
        health_score = calculate_financial_health_score(user_id)
        if health_score >= 80:
            insights.append("Excellent financial health! Keep up the great work.")
        elif health_score >= 60:
            insights.append("Good financial health. Consider increasing your savings rate.")
        elif health_score >= 40:
            insights.append("Fair financial health. Focus on reducing expenses and increasing savings.")
        else:
            insights.append("Poor financial health. Consider creating a budget and reducing expenses.")
        
        return jsonify({
            'success': True,
            'insights': insights,
            'health_score': health_score,
            'total_income': total_income,
            'total_expenses': total_expenses,
            'total_savings': total_savings,
            'month_income': month_income,
            'month_expenses': month_expenses
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/profile', methods=['GET', 'POST'])
def profile_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        # Update profile fields
        user.first_name = request.form.get('first_name', user.first_name)
        user.last_name = request.form.get('last_name', user.last_name)
        user.email = request.form.get('email', user.email)
        user.age = request.form.get('age', user.age)
        user.income = request.form.get('income', user.income)
        user.currency = request.form.get('currency', user.currency)
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile_page'))
    return render_template('profile.html', user=user)

@app.route('/calendar')
def calendar_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('calendar.html')

@app.route('/export/transactions')
def export_transactions_csv():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user_id = session['user_id']
    transactions = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.date.desc()).all()
    def generate():
        data = [['Date', 'Amount', 'Category', 'Type', 'Description', 'Currency']]
        for t in transactions:
            data.append([
                t.date.strftime('%Y-%m-%d'),
                t.amount,
                t.category,
                t.transaction_type,
                t.description,
                getattr(t, 'currency', 'USD')
            ])
        for row in data:
            yield ','.join(map(str, row)) + '\n'
    return Response(generate(), mimetype='text/csv', headers={
        'Content-Disposition': 'attachment; filename=transactions.csv'
    })

@app.route('/export/budgets')
def export_budgets_csv():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user_id = session['user_id']
    budgets = Budget.query.filter_by(user_id=user_id).order_by(Budget.month.desc()).all()
    def generate():
        data = [['Month', 'Category', 'Amount', 'Description']]
        for b in budgets:
            data.append([
                b.month,
                b.category,
                b.amount,
                b.description or ''
            ])
        for row in data:
            yield ','.join(map(str, row)) + '\n'
    return Response(generate(), mimetype='text/csv', headers={
        'Content-Disposition': 'attachment; filename=budgets.csv'
    })

@app.route('/receipts')
def receipts_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user_id = session['user_id']
    user = User.query.get(user_id)
    # Currency symbol mapping
    currency_symbols = {
        'USD': '$', 'EUR': '€', 'INR': '₹', 'GBP': '£', 'JPY': '¥',
        'AUD': 'A$', 'CAD': 'C$', 'SGD': 'S$', 'CNY': '¥', 'ZAR': 'R'
    }
    currency_symbol = currency_symbols.get(user.currency, user.currency)
    receipts = Receipt.query.filter_by(user_id=user_id).order_by(Receipt.created_at.desc()).all()
    return render_template('receipts.html', receipts=receipts, currency_symbol=currency_symbol)

@app.route('/upload-receipt', methods=['POST'])
def upload_receipt():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user_id = session['user_id']
    file = request.files.get('receipt_file')
    if not file or file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('receipts_page'))
    # Save file
    receipts_dir = os.path.join('static', 'receipts')
    os.makedirs(receipts_dir, exist_ok=True)
    filename = file.filename
    file_path = os.path.join(receipts_dir, filename)
    file.save(file_path)
    # OCR using Google Vision API
    try:
        ocr_text = analyze_receipt_vision(file_path)
    except Exception as e:
        ocr_text = f'OCR error: {e}'
    # Save to DB
    receipt = Receipt(
        user_id=user_id,
        filename=filename,
        original_filename=filename,
        file_path=file_path,
        ocr_text=ocr_text,
        is_processed=True
    )
    db.session.add(receipt)
    db.session.commit()
    flash('Receipt uploaded and scanned!', 'success')
    return redirect(url_for('receipts_page'))

@app.route('/tax-summary')
def tax_summary_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user_id = session['user_id']
    user = User.query.get(user_id)
    # Currency symbol mapping
    currency_symbols = {
        'USD': '$', 'EUR': '€', 'INR': '₹', 'GBP': '£', 'JPY': '¥',
        'AUD': 'A$', 'CAD': 'C$', 'SGD': 'S$', 'CNY': '¥', 'ZAR': 'R'
    }
    currency_symbol = currency_symbols.get(user.currency, user.currency)
    # Date range
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    if not start_date:
        start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
    tx_query = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.is_tax_deductible == True,
        Transaction.date >= datetime.strptime(start_date, '%Y-%m-%d'),
        Transaction.date <= datetime.strptime(end_date, '%Y-%m-%d')
    ).order_by(Transaction.date.desc())
    transactions = tx_query.all()
    total_tax_deductible = sum(t.amount for t in transactions)
    return render_template('tax_summary.html',
        transactions=transactions,
        total_tax_deductible=total_tax_deductible,
        start_date=start_date,
        end_date=end_date,
        currency_symbol=currency_symbol)

@app.route('/export/tax-deductible')
def export_tax_deductible_csv():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user_id = session['user_id']
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    if not start_date:
        start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
    tx_query = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.is_tax_deductible == True,
        Transaction.date >= datetime.strptime(start_date, '%Y-%m-%d'),
        Transaction.date <= datetime.strptime(end_date, '%Y-%m-%d')
    ).order_by(Transaction.date.desc())
    transactions = tx_query.all()
    def generate():
        data = [['Date', 'Description', 'Category', 'Amount']]
        for t in transactions:
            data.append([
                t.date.strftime('%Y-%m-%d'),
                t.description,
                t.category,
                t.amount
            ])
        for row in data:
            yield ','.join(map(str, row)) + '\n'
    return Response(generate(), mimetype='text/csv', headers={
        'Content-Disposition': 'attachment; filename=tax_deductible.csv'
    })

@app.route('/toggle-tax-deductible/<int:tx_id>', methods=['POST'])
def toggle_tax_deductible(tx_id):
    if 'user_id' not in session:
        return {'success': False, 'error': 'Not logged in'}, 401
    user_id = session['user_id']
    tx = Transaction.query.filter_by(id=tx_id, user_id=user_id).first()
    if not tx:
        return {'success': False, 'error': 'Transaction not found'}, 404
    data = request.get_json()
    tx.is_tax_deductible = bool(data.get('is_tax_deductible', False))
    db.session.commit()
    return {'success': True}

@app.route('/api/chatbot', methods=['POST'])
def chatbot_api():
    data = request.get_json()
    user_message = data.get('message', '')
    session_id = str(uuid.uuid4())
    if not user_message:
        return {'response': 'Please enter a message.'}, 400
    try:
        ai_response = send_to_dialogflow(session_id, user_message)
        return {'response': ai_response}
    except Exception as e:
        return {'response': f'AI error: {e}'}, 500

@app.route('/api/predict', methods=['POST'])
def api_predict():
    data = request.get_json()
    input_data = data.get('data')
    if not input_data:
        return {'error': 'No data provided'}, 400
    try:
        prediction = predict_with_vertex(input_data)
        return {'prediction': prediction}
    except Exception as e:
        return {'error': str(e)}, 500

@app.route('/api/anomaly', methods=['POST'])
def api_anomaly():
    data = request.get_json()
    input_data = data.get('data')
    if not input_data:
        return {'error': 'No data provided'}, 400
    try:
        result = detect_anomaly_vertex(input_data)
        return {'anomaly': result}
    except Exception as e:
        return {'error': str(e)}, 500

# Create database tables
with app.app_context():
    db.create_all()

@app.route('/status')
def status():
    """Application status and health check"""
    try:
        # Check database connection
        db.session.execute('SELECT 1')
        
        # Get basic stats
        user_count = User.query.count()
        transaction_count = Transaction.query.count()
        goal_count = FinancialGoal.query.count()
        budget_count = Budget.query.count()
        
        return jsonify({
            'status': 'healthy',
            'message': 'Financial Twin is running successfully',
            'database': 'connected',
            'stats': {
                'users': user_count,
                'transactions': transaction_count,
                'goals': goal_count,
                'budgets': budget_count
            },
            'features': {
                'charts': 'enabled',
                'reports': 'enabled',
                'forecasting': 'enabled',
                'ai_chat': 'enabled',
                'pdf_reports': 'enabled'
            },
            'version': '1.0.0'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Application error: {str(e)}',
            'database': 'disconnected'
        }), 500

if __name__ == '__main__':
    print("🚀 Financial Twin Application Starting...")
    print("📊 Database: SQLite")
    print("🌐 Server: http://localhost:5000")
    print("📈 Features: Charts, Reports, Forecasting, AI Chat")
    print("✅ Ready to use!")
    app.run(debug=True, host='0.0.0.0', port=5000) 