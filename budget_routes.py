from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Budget, Transaction
from datetime import datetime, timedelta

budget_bp = Blueprint('budgets', __name__)

@budget_bp.route('/', methods=['POST'])
@jwt_required()
def create_budget():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    budget = Budget(
        user_id=user_id,
        category=data['category'],
        amount=data['amount'],
        month=data['month']
    )
    
    db.session.add(budget)
    db.session.commit()
    
    return jsonify({'message': 'Budget created successfully', 'id': budget.id}), 201

@budget_bp.route('/', methods=['GET'])
@jwt_required()
def get_budgets():
    user_id = get_jwt_identity()
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    
    budgets = Budget.query.filter_by(user_id=user_id, month=month).all()
    
    budgets_data = []
    for budget in budgets:
        # Calculate spent amount for this category in this month
        start_date = datetime.strptime(month + '-01', '%Y-%m-%d')
        if month.split('-')[1] == '12':
            end_date = datetime.strptime(f"{month.split('-')[0]}-01-01", '%Y-%m-%d') + timedelta(days=365)
        else:
            end_date = datetime.strptime(f"{month.split('-')[0]}-{int(month.split('-')[1])+1:02d}-01", '%Y-%m-%d')
        
        spent = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.category == budget.category,
            Transaction.date >= start_date,
            Transaction.date < end_date,
            Transaction.transaction_type == 'expense'
        ).scalar() or 0
        
        budgets_data.append({
            'id': budget.id,
            'category': budget.category,
            'budget_amount': budget.amount,
            'spent_amount': spent,
            'remaining': budget.amount - spent,
            'percentage_used': (spent / budget.amount * 100) if budget.amount > 0 else 0
        })
    
    return jsonify(budgets_data)

@budget_bp.route('/<int:budget_id>', methods=['PUT'])
@jwt_required()
def update_budget(budget_id):
    user_id = get_jwt_identity()
    data = request.get_json()
    
    budget = Budget.query.filter_by(id=budget_id, user_id=user_id).first()
    if not budget:
        return jsonify({'error': 'Budget not found'}), 404
    
    budget.amount = data.get('amount', budget.amount)
    budget.category = data.get('category', budget.category)
    
    db.session.commit()
    return jsonify({'message': 'Budget updated successfully'})

@budget_bp.route('/<int:budget_id>', methods=['DELETE'])
@jwt_required()
def delete_budget(budget_id):
    user_id = get_jwt_identity()
    
    budget = Budget.query.filter_by(id=budget_id, user_id=user_id).first()
    if not budget:
        return jsonify({'error': 'Budget not found'}), 404
    
    db.session.delete(budget)
    db.session.commit()
    
    return jsonify({'message': 'Budget deleted successfully'})

@budget_bp.route('/alerts', methods=['GET'])
@jwt_required()
def get_budget_alerts():
    user_id = get_jwt_identity()
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    
    budgets = Budget.query.filter_by(user_id=user_id, month=month).all()
    alerts = []
    
    for budget in budgets:
        start_date = datetime.strptime(month + '-01', '%Y-%m-%d')
        if month.split('-')[1] == '12':
            end_date = datetime.strptime(f"{month.split('-')[0]}-01-01", '%Y-%m-%d') + timedelta(days=365)
        else:
            end_date = datetime.strptime(f"{month.split('-')[0]}-{int(month.split('-')[1])+1:02d}-01", '%Y-%m-%d')
        
        spent = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.category == budget.category,
            Transaction.date >= start_date,
            Transaction.date < end_date,
            Transaction.transaction_type == 'expense'
        ).scalar() or 0
        
        percentage_used = (spent / budget.amount * 100) if budget.amount > 0 else 0
        
        if percentage_used >= 100:
            alerts.append({
                'type': 'exceeded',
                'category': budget.category,
                'message': f'Budget exceeded for {budget.category} by ₹{spent - budget.amount:.2f}',
                'severity': 'high'
            })
        elif percentage_used >= 80:
            alerts.append({
                'type': 'warning',
                'category': budget.category,
                'message': f'Budget for {budget.category} is {percentage_used:.1f}% used',
                'severity': 'medium'
            })
    
    return jsonify(alerts) 