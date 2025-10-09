from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Investment, User
from datetime import datetime
import requests

investment_bp = Blueprint('investment', __name__)

@investment_bp.route('/investments', methods=['POST'])
@jwt_required()
def add_investment():
    """Add a new investment to portfolio"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        investment = Investment(
            user_id=user_id,
            name=data['name'],
            type=data['type'],
            symbol=data.get('symbol'),
            quantity=float(data['quantity']),
            purchase_price=float(data['purchase_price']),
            current_price=float(data.get('current_price', data['purchase_price'])),
            purchase_date=datetime.strptime(data['purchase_date'], '%Y-%m-%d').date(),
            notes=data.get('notes', '')
        )
        
        db.session.add(investment)
        db.session.commit()
        
        return jsonify({
            'message': 'Investment added successfully',
            'investment': {
                'id': investment.id,
                'name': investment.name,
                'type': investment.type,
                'symbol': investment.symbol,
                'quantity': investment.quantity,
                'purchase_price': investment.purchase_price,
                'current_price': investment.current_price,
                'purchase_date': investment.purchase_date.strftime('%Y-%m-%d'),
                'total_value': investment.quantity * investment.current_price,
                'gain_loss': (investment.current_price - investment.purchase_price) * investment.quantity,
                'gain_loss_percent': ((investment.current_price - investment.purchase_price) / investment.purchase_price) * 100
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@investment_bp.route('/investments', methods=['GET'])
@jwt_required()
def get_investments():
    """Get all investments for user"""
    user_id = get_jwt_identity()
    investments = Investment.query.filter_by(user_id=user_id).all()
    
    portfolio_data = []
    total_invested = 0
    total_current_value = 0
    total_gain_loss = 0
    
    for inv in investments:
        current_value = inv.quantity * (inv.current_price or inv.purchase_price)
        invested_value = inv.quantity * inv.purchase_price
        gain_loss = current_value - invested_value
        
        total_invested += invested_value
        total_current_value += current_value
        total_gain_loss += gain_loss
        
        portfolio_data.append({
            'id': inv.id,
            'name': inv.name,
            'type': inv.type,
            'symbol': inv.symbol,
            'quantity': inv.quantity,
            'purchase_price': inv.purchase_price,
            'current_price': inv.current_price,
            'purchase_date': inv.purchase_date.strftime('%Y-%m-%d'),
            'total_value': current_value,
            'gain_loss': gain_loss,
            'gain_loss_percent': (gain_loss / invested_value) * 100 if invested_value > 0 else 0,
            'notes': inv.notes
        })
    
    return jsonify({
        'investments': portfolio_data,
        'summary': {
            'total_invested': total_invested,
            'total_current_value': total_current_value,
            'total_gain_loss': total_gain_loss,
            'total_gain_loss_percent': (total_gain_loss / total_invested) * 100 if total_invested > 0 else 0
        }
    })

@investment_bp.route('/investments/<int:investment_id>', methods=['PUT'])
@jwt_required()
def update_investment(investment_id):
    """Update investment details"""
    user_id = get_jwt_identity()
    investment = Investment.query.filter_by(id=investment_id, user_id=user_id).first()
    
    if not investment:
        return jsonify({'error': 'Investment not found'}), 404
    
    data = request.get_json()
    
    try:
        if 'name' in data:
            investment.name = data['name']
        if 'current_price' in data:
            investment.current_price = float(data['current_price'])
        if 'quantity' in data:
            investment.quantity = float(data['quantity'])
        if 'notes' in data:
            investment.notes = data['notes']
        
        investment.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Investment updated successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@investment_bp.route('/investments/<int:investment_id>', methods=['DELETE'])
@jwt_required()
def delete_investment(investment_id):
    """Delete an investment"""
    user_id = get_jwt_identity()
    investment = Investment.query.filter_by(id=investment_id, user_id=user_id).first()
    
    if not investment:
        return jsonify({'error': 'Investment not found'}), 404
    
    try:
        db.session.delete(investment)
        db.session.commit()
        return jsonify({'message': 'Investment deleted successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@investment_bp.route('/investments/portfolio-summary', methods=['GET'])
@jwt_required()
def get_portfolio_summary():
    """Get portfolio summary and analytics"""
    user_id = get_jwt_identity()
    investments = Investment.query.filter_by(user_id=user_id).all()
    
    if not investments:
        return jsonify({
            'message': 'No investments found',
            'summary': {
                'total_invested': 0,
                'total_current_value': 0,
                'total_gain_loss': 0,
                'total_gain_loss_percent': 0,
                'best_performer': None,
                'worst_performer': None,
                'asset_allocation': {}
            }
        })
    
    total_invested = 0
    total_current_value = 0
    total_gain_loss = 0
    asset_allocation = {}
    performers = []
    
    for inv in investments:
        current_value = inv.quantity * (inv.current_price or inv.purchase_price)
        invested_value = inv.quantity * inv.purchase_price
        gain_loss = current_value - invested_value
        gain_loss_percent = (gain_loss / invested_value) * 100 if invested_value > 0 else 0
        
        total_invested += invested_value
        total_current_value += current_value
        total_gain_loss += gain_loss
        
        # Asset allocation
        if inv.type not in asset_allocation:
            asset_allocation[inv.type] = {'value': 0, 'percentage': 0}
        asset_allocation[inv.type]['value'] += current_value
        
        # Track performers
        performers.append({
            'name': inv.name,
            'symbol': inv.symbol,
            'gain_loss_percent': gain_loss_percent,
            'gain_loss': gain_loss
        })
    
    # Calculate asset allocation percentages
    for asset_type in asset_allocation:
        asset_allocation[asset_type]['percentage'] = (asset_allocation[asset_type]['value'] / total_current_value) * 100
    
    # Find best and worst performers
    performers.sort(key=lambda x: x['gain_loss_percent'], reverse=True)
    best_performer = performers[0] if performers else None
    worst_performer = performers[-1] if performers else None
    
    return jsonify({
        'summary': {
            'total_invested': total_invested,
            'total_current_value': total_current_value,
            'total_gain_loss': total_gain_loss,
            'total_gain_loss_percent': (total_gain_loss / total_invested) * 100 if total_invested > 0 else 0,
            'best_performer': best_performer,
            'worst_performer': worst_performer,
            'asset_allocation': asset_allocation
        }
    }) 