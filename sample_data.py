from app import app
from models import db, User, Transaction, Investment, Bill, ExpenseSplit, ExpenseSplitParticipant, FinancialMilestone, Receipt
from datetime import datetime, date, timedelta
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt(app)

with app.app_context():
    # 1. Create demo user if not exists
    user = User.query.filter_by(username='demo').first()
    if not user:
        user = User(
            username='demo',
            email='demo@financialtwin.com',
            password_hash=bcrypt.generate_password_hash('demo123').decode('utf-8'),
            first_name='Demo',
            last_name='User',
            age=30,
            income=100000,
            currency='USD',
            emergency_fund_target=5000
        )
        db.session.add(user)
        db.session.commit()
    print(f"Demo user ID: {user.id}")

    # 2. Add sample transactions
    if not Transaction.query.filter_by(user_id=user.id).first():
        txs = [
            Transaction(user_id=user.id, amount=1200, category='Salary', category_id=None, description='Monthly salary', date=datetime.now() - timedelta(days=30), transaction_type='income', currency='USD'),
            Transaction(user_id=user.id, amount=200, category='Food & Dining', category_id=None, description='Groceries', date=datetime.now() - timedelta(days=25), transaction_type='expense', currency='USD'),
            Transaction(user_id=user.id, amount=80, category='Transportation', category_id=None, description='Gas', date=datetime.now() - timedelta(days=20), transaction_type='expense', currency='USD'),
            Transaction(user_id=user.id, amount=150, category='Shopping', category_id=None, description='Clothes', date=datetime.now() - timedelta(days=15), transaction_type='expense', currency='USD'),
            Transaction(user_id=user.id, amount=50, category='Entertainment', category_id=None, description='Movies', date=datetime.now() - timedelta(days=10), transaction_type='expense', currency='USD'),
        ]
        db.session.add_all(txs)
        db.session.commit()
        print("Sample transactions added.")

    # 3. Add sample investments
    if not Investment.query.filter_by(user_id=user.id).first():
        invs = [
            Investment(user_id=user.id, name='Apple Inc.', type='stock', symbol='AAPL', quantity=10, purchase_price=150, current_price=180, purchase_date=date.today() - timedelta(days=365), notes='Long term'),
            Investment(user_id=user.id, name='Vanguard S&P 500', type='etf', symbol='VOO', quantity=5, purchase_price=400, current_price=420, purchase_date=date.today() - timedelta(days=200), notes='ETF investment'),
        ]
        db.session.add_all(invs)
        db.session.commit()
        print("Sample investments added.")

    # 4. Add sample bills
    if not Bill.query.filter_by(user_id=user.id).first():
        bills = [
            Bill(user_id=user.id, name='Electricity', amount=60, due_date=date.today() + timedelta(days=5), frequency='monthly', category='Utilities', description='Electric bill', reminder_days=3),
            Bill(user_id=user.id, name='Internet', amount=40, due_date=date.today() + timedelta(days=10), frequency='monthly', category='Utilities', description='Internet bill', reminder_days=2),
        ]
        db.session.add_all(bills)
        db.session.commit()
        print("Sample bills added.")

    # 5. Add sample expense split
    if not ExpenseSplit.query.filter_by(user_id=user.id).first():
        split = ExpenseSplit(user_id=user.id, title='Dinner with friends', total_amount=120, description='Group dinner', date=date.today() - timedelta(days=3))
        db.session.add(split)
        db.session.flush()
        participants = [
            ExpenseSplitParticipant(expense_split_id=split.id, name='Alice', email='alice@example.com', amount_owed=40),
            ExpenseSplitParticipant(expense_split_id=split.id, name='Bob', email='bob@example.com', amount_owed=40),
            ExpenseSplitParticipant(expense_split_id=split.id, name='Demo User', email='demo@financialtwin.com', amount_owed=40, is_settled=True, amount_paid=40),
        ]
        db.session.add_all(participants)
        db.session.commit()
        print("Sample expense split added.")

    # 6. Add sample financial milestone
    if not FinancialMilestone.query.filter_by(user_id=user.id).first():
        milestone = FinancialMilestone(user_id=user.id, title='First $10k Saved', description='Save $10,000 in total', target_amount=10000, achieved_amount=5000, target_date=date.today() + timedelta(days=180), is_achieved=False, category='savings')
        db.session.add(milestone)
        db.session.commit()
        print("Sample milestone added.")

    # 7. Add sample receipt (dummy, no file)
    if not Receipt.query.filter_by(user_id=user.id).first():
        receipt = Receipt(user_id=user.id, filename='receipt1.jpg', original_filename='receipt1.jpg', file_path='/receipts/receipt1.jpg', amount=200, category='Food & Dining', merchant='Supermarket', date=date.today() - timedelta(days=25), ocr_text='Sample receipt text', is_processed=True)
        db.session.add(receipt)
        db.session.commit()
        print("Sample receipt added.")

    print("All sample data added!") 