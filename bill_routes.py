from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Bill, User
from datetime import datetime, date, timedelta

bill_bp = Blueprint('bill', __name__)

@bill_bp.route('/bills', methods=['POST'])
@jwt_required()
def add_bill():
    """Add a new bill"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        bill = Bill(
            user_id=user_id,
            name=data['name'],
            amount=float(data['amount']),
            due_date=datetime.strptime(data['due_date'], '%Y-%m-%d').date(),
            frequency=data.get('frequency', 'monthly'),
            category=data.get('category', 'Bills'),
            description=data.get('description', ''),
            reminder_days=data.get('reminder_days', 3)
        )
        
        db.session.add(bill)
        db.session.commit()
        
        return jsonify({
            'message': 'Bill added successfully',
            'bill': {
                'id': bill.id,
                'name': bill.name,
                'amount': bill.amount,
                'due_date': bill.due_date.strftime('%Y-%m-%d'),
                'frequency': bill.frequency,
                'category': bill.category,
                'description': bill.description,
                'is_paid': bill.is_paid,
                'reminder_days': bill.reminder_days,
                'days_until_due': (bill.due_date - date.today()).days
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@bill_bp.route('/bills', methods=['GET'])
@jwt_required()
def get_bills():
    """Get all bills for user"""
    user_id = get_jwt_identity()
    bills = Bill.query.filter_by(user_id=user_id).order_by(Bill.due_date).all()
    
    bills_data = []
    total_paid = 0
    total_unpaid = 0
    overdue_bills = 0
    
    for bill in bills:
        days_until_due = (bill.due_date - date.today()).days
        is_overdue = days_until_due < 0 and not bill.is_paid
        
        if is_overdue:
            overdue_bills += 1
        
        if bill.is_paid:
            total_paid += bill.amount
        else:
            total_unpaid += bill.amount
        
        bills_data.append({
            'id': bill.id,
            'name': bill.name,
            'amount': bill.amount,
            'due_date': bill.due_date.strftime('%Y-%m-%d'),
            'frequency': bill.frequency,
            'category': bill.category,
            'description': bill.description,
            'is_paid': bill.is_paid,
            'reminder_days': bill.reminder_days,
            'days_until_due': days_until_due,
            'is_overdue': is_overdue,
            'last_paid_date': bill.last_paid_date.strftime('%Y-%m-%d') if bill.last_paid_date else None
        })
    
    return jsonify({
        'bills': bills_data,
        'summary': {
            'total_bills': len(bills),
            'total_paid': total_paid,
            'total_unpaid': total_unpaid,
            'overdue_bills': overdue_bills
        }
    })

@bill_bp.route('/bills/<int:bill_id>', methods=['PUT'])
@jwt_required()
def update_bill(bill_id):
    """Update bill details"""
    user_id = get_jwt_identity()
    bill = Bill.query.filter_by(id=bill_id, user_id=user_id).first()
    
    if not bill:
        return jsonify({'error': 'Bill not found'}), 404
    
    data = request.get_json()
    
    try:
        if 'name' in data:
            bill.name = data['name']
        if 'amount' in data:
            bill.amount = float(data['amount'])
        if 'due_date' in data:
            bill.due_date = datetime.strptime(data['due_date'], '%Y-%m-%d').date()
        if 'frequency' in data:
            bill.frequency = data['frequency']
        if 'category' in data:
            bill.category = data['category']
        if 'description' in data:
            bill.description = data['description']
        if 'reminder_days' in data:
            bill.reminder_days = int(data['reminder_days'])
        
        db.session.commit()
        
        return jsonify({'message': 'Bill updated successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@bill_bp.route('/bills/<int:bill_id>/mark-paid', methods=['PUT'])
@jwt_required()
def mark_bill_paid(bill_id):
    """Mark a bill as paid"""
    user_id = get_jwt_identity()
    bill = Bill.query.filter_by(id=bill_id, user_id=user_id).first()
    
    if not bill:
        return jsonify({'error': 'Bill not found'}), 404
    
    try:
        bill.is_paid = True
        bill.last_paid_date = date.today()
        
        # Calculate next due date based on frequency
        if bill.frequency == 'weekly':
            bill.due_date = bill.due_date + timedelta(weeks=1)
        elif bill.frequency == 'monthly':
            # Simple monthly calculation (30 days)
            bill.due_date = bill.due_date + timedelta(days=30)
        elif bill.frequency == 'quarterly':
            bill.due_date = bill.due_date + timedelta(days=90)
        elif bill.frequency == 'yearly':
            bill.due_date = bill.due_date + timedelta(days=365)
        
        db.session.commit()
        
        return jsonify({'message': 'Bill marked as paid'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@bill_bp.route('/bills/<int:bill_id>', methods=['DELETE'])
@jwt_required()
def delete_bill(bill_id):
    """Delete a bill"""
    user_id = get_jwt_identity()
    bill = Bill.query.filter_by(id=bill_id, user_id=user_id).first()
    
    if not bill:
        return jsonify({'error': 'Bill not found'}), 404
    
    try:
        db.session.delete(bill)
        db.session.commit()
        return jsonify({'message': 'Bill deleted successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@bill_bp.route('/bills/reminders', methods=['GET'])
@jwt_required()
def get_bill_reminders():
    """Get bills that need reminders"""
    user_id = get_jwt_identity()
    today = date.today()
    
    # Get bills that are due within the reminder period
    bills = Bill.query.filter_by(user_id=user_id, is_paid=False).all()
    
    reminders = []
    for bill in bills:
        days_until_due = (bill.due_date - today).days
        
        # Check if bill is due within reminder period
        if days_until_due <= bill.reminder_days:
            reminders.append({
                'id': bill.id,
                'name': bill.name,
                'amount': bill.amount,
                'due_date': bill.due_date.strftime('%Y-%m-%d'),
                'days_until_due': days_until_due,
                'is_overdue': days_until_due < 0,
                'category': bill.category,
                'urgency': 'overdue' if days_until_due < 0 else 'due_soon' if days_until_due <= 1 else 'reminder'
            })
    
    # Sort by urgency and due date
    reminders.sort(key=lambda x: (x['days_until_due'], x['name']))
    
    return jsonify({
        'reminders': reminders,
        'total_reminders': len(reminders),
        'overdue_count': len([r for r in reminders if r['is_overdue']]),
        'due_soon_count': len([r for r in reminders if r['urgency'] == 'due_soon'])
    })

@bill_bp.route('/bills/upcoming', methods=['GET'])
@jwt_required()
def get_upcoming_bills():
    """Get upcoming bills for the next 30 days"""
    user_id = get_jwt_identity()
    today = date.today()
    thirty_days_later = today + timedelta(days=30)
    
    bills = Bill.query.filter(
        Bill.user_id == user_id,
        Bill.due_date >= today,
        Bill.due_date <= thirty_days_later
    ).order_by(Bill.due_date).all()
    
    upcoming_bills = []
    total_amount = 0
    
    for bill in bills:
        days_until_due = (bill.due_date - today).days
        upcoming_bills.append({
            'id': bill.id,
            'name': bill.name,
            'amount': bill.amount,
            'due_date': bill.due_date.strftime('%Y-%m-%d'),
            'days_until_due': days_until_due,
            'category': bill.category,
            'frequency': bill.frequency
        })
        total_amount += bill.amount
    
    return jsonify({
        'upcoming_bills': upcoming_bills,
        'total_amount': total_amount,
        'bill_count': len(upcoming_bills)
    }) 