from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Transaction, Bill
from datetime import datetime

calendar_bp = Blueprint('calendar', __name__)

@calendar_bp.route('/calendar/events', methods=['GET'])
@jwt_required()
def get_calendar_events():
    user_id = get_jwt_identity()
    # Get all transactions and bills for the user
    transactions = Transaction.query.filter_by(user_id=user_id).all()
    bills = Bill.query.filter_by(user_id=user_id).all()
    
    events = []
    for tx in transactions:
        events.append({
            'id': f'tx-{tx.id}',
            'title': f"{tx.category}: {tx.amount}",
            'start': tx.date.strftime('%Y-%m-%d'),
            'type': tx.transaction_type,
            'description': tx.description,
            'color': '#4e73df' if tx.transaction_type == 'income' else '#e74a3b',
        })
    for bill in bills:
        events.append({
            'id': f'bill-{bill.id}',
            'title': f"Bill: {bill.name} ({bill.amount})",
            'start': bill.due_date.strftime('%Y-%m-%d'),
            'type': 'bill',
            'description': bill.description,
            'color': '#f6c23e',
        })
    return jsonify({'events': events}) 