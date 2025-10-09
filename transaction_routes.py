from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Transaction
import pandas as pd
from datetime import datetime

transaction_bp = Blueprint('transactions', __name__)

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

@transaction_bp.route('/', methods=['POST'])
@jwt_required()
def add_transaction():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    # Auto-categorize if category not provided
    category = data.get('category')
    if not category and data.get('description'):
        category = auto_categorize_transaction(data['description'])
    
    transaction = Transaction(
        user_id=user_id,
        amount=data['amount'],
        category=category or 'Other',
        description=data.get('description', ''),
        date=datetime.fromisoformat(data['date']),
        transaction_type=data.get('transaction_type', 'expense')
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    return jsonify({
        'message': 'Transaction added successfully', 
        'id': transaction.id,
        'auto_categorized': not data.get('category') and data.get('description')
    }), 201

@transaction_bp.route('/', methods=['GET'])
@jwt_required()
def get_transactions():
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    category = request.args.get('category')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = Transaction.query.filter_by(user_id=user_id)
    
    if category:
        query = query.filter_by(category=category)
    
    if start_date:
        query = query.filter(Transaction.date >= datetime.fromisoformat(start_date))
    
    if end_date:
        query = query.filter(Transaction.date <= datetime.fromisoformat(end_date))
    
    transactions = query.order_by(Transaction.date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'transactions': [{
            'id': t.id,
            'amount': t.amount,
            'category': t.category,
            'description': t.description,
            'date': t.date.isoformat(),
            'transaction_type': t.transaction_type
        } for t in transactions.items],
        'total': transactions.total,
        'pages': transactions.pages,
        'current_page': page
    })

@transaction_bp.route('/import', methods=['POST'])
@jwt_required()
def import_transactions():
    user_id = get_jwt_identity()
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        df = pd.read_csv(file)
        required_columns = ['amount', 'category', 'date']
        
        if not all(col in df.columns for col in required_columns):
            return jsonify({'error': 'CSV must contain amount, category, and date columns'}), 400
        
        transactions_added = 0
        for _, row in df.iterrows():
            transaction = Transaction(
                user_id=user_id,
                amount=float(row['amount']),
                category=row['category'],
                description=row.get('description', ''),
                date=pd.to_datetime(row['date']),
                transaction_type=row.get('transaction_type', 'expense')
            )
            db.session.add(transaction)
            transactions_added += 1
        
        db.session.commit()
        return jsonify({'message': f'{transactions_added} transactions imported successfully'})
    
    except Exception as e:
        return jsonify({'error': f'Error importing transactions: {str(e)}'}), 400 