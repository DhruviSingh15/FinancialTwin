from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, FinancialGoal
from datetime import datetime

goals_bp = Blueprint('goals', __name__)

@goals_bp.route('/', methods=['POST'])
@jwt_required()
def create_goal():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    goal = FinancialGoal(
        user_id=user_id,
        name=data['name'],
        target_amount=data['target_amount'],
        deadline=datetime.fromisoformat(data['deadline'])
    )
    
    db.session.add(goal)
    db.session.commit()
    
    return jsonify({'message': 'Goal created successfully', 'id': goal.id}), 201

@goals_bp.route('/', methods=['GET'])
@jwt_required()
def get_goals():
    user_id = get_jwt_identity()
    goals = FinancialGoal.query.filter_by(user_id=user_id).all()
    
    goals_data = []
    for goal in goals:
        progress = (goal.current_amount / goal.target_amount * 100) if goal.target_amount > 0 else 0
        goals_data.append({
            'id': goal.id,
            'name': goal.name,
            'target_amount': goal.target_amount,
            'current_amount': goal.current_amount,
            'progress': progress,
            'deadline': goal.deadline.isoformat(),
            'created_at': goal.created_at.isoformat()
        })
    
    return jsonify(goals_data)

@goals_bp.route('/<int:goal_id>/progress', methods=['PUT'])
@jwt_required()
def update_goal_progress(goal_id):
    user_id = get_jwt_identity()
    data = request.get_json()
    
    goal = FinancialGoal.query.filter_by(id=goal_id, user_id=user_id).first()
    if not goal:
        return jsonify({'error': 'Goal not found'}), 404
    
    goal.current_amount = data['current_amount']
    db.session.commit()
    
    return jsonify({'message': 'Goal progress updated successfully'})

@goals_bp.route('/<int:goal_id>', methods=['DELETE'])
@jwt_required()
def delete_goal(goal_id):
    user_id = get_jwt_identity()
    
    goal = FinancialGoal.query.filter_by(id=goal_id, user_id=user_id).first()
    if not goal:
        return jsonify({'error': 'Goal not found'}), 404
    
    db.session.delete(goal)
    db.session.commit()
    
    return jsonify({'message': 'Goal deleted successfully'}) 