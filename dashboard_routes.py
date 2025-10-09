from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Transaction
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/summary', methods=['GET'])
@jwt_required()
def get_dashboard_summary():
    user_id = get_jwt_identity()
    period = request.args.get('period', 'month')  # 'week', 'month', 'year'
    
    now = datetime.now()
    if period == 'week':
        start_date = now - timedelta(days=7)
    elif period == 'month':
        start_date = now.replace(day=1)
    else:  # year
        start_date = now.replace(month=1, day=1)
    
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= start_date
    ).all()
    
    income = sum(t.amount for t in transactions if t.transaction_type == 'income')
    expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
    savings = income - expenses
    
    # Category breakdown
    category_expenses = {}
    for t in transactions:
        if t.transaction_type == 'expense':
            category_expenses[t.category] = category_expenses.get(t.category, 0) + t.amount
    
    return jsonify({
        'income': income,
        'expenses': expenses,
        'savings': savings,
        'savings_rate': (savings / income * 100) if income > 0 else 0,
        'category_breakdown': category_expenses,
        'period': period
    })

@dashboard_bp.route('/spending-trends', methods=['GET'])
@jwt_required()
def get_spending_trends():
    user_id = get_jwt_identity()
    months = request.args.get('months', 6, type=int)
    
    trends = []
    for i in range(months):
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
        
        income = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.date >= month_start,
            Transaction.date < month_end,
            Transaction.transaction_type == 'income'
        ).scalar() or 0
        
        trends.append({
            'month': date.strftime('%Y-%m'), 
            'expenses': expenses,
            'income': income,
            'savings': income - expenses
        })
    
    return jsonify(trends)

@dashboard_bp.route('/category-pie', methods=['GET'])
@jwt_required()
def get_category_pie_data():
    user_id = get_jwt_identity() 
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    
    start_date = datetime.strptime(month + '-01', '%Y-%m-%d')
    if month.split('-')[1] == '12':
        end_date = datetime.strptime(f"{month.split('-')[0]}-01-01", '%Y-%m-%d') + timedelta(days=365)
    else:
        end_date = datetime.strptime(f"{month.split('-')[0]}-{int(month.split('-')[1])+1:02d}-01", '%Y-%m-%d')
    
    transactions = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= start_date,
        Transaction.date < end_date,
        Transaction.transaction_type == 'expense'
    ).all()
    
    category_data = {}
    for t in transactions:
        category_data[t.category] = category_data.get(t.category, 0) + t.amount
    
    return jsonify([{'category': k, 'amount': v} for k, v in category_data.items()]) 