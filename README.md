# Financial Twin - Your Digital Financial Life

A comprehensive Flask-based financial management application that serves as your digital twin for financial life management.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install all requirements
pip install Flask Flask-SQLAlchemy Flask-Bcrypt Flask-JWT-Extended flask-cors python-dotenv pandas statsmodels reportlab pytest
```

### 2. Run the Application
```bash
python app.py
```

### 3. Access the Application
Open your browser and go to: `http://localhost:5000`

### 4. Test with Demo Data
Visit `http://localhost:5000/test-setup` to create a demo user with sample data, then login with:
- **Username:** `demo`
- **Password:** `demo123`

## ✨ Features

### 🔐 Authentication
- User registration and login
- Secure password hashing with bcrypt
- Session-based authentication for web interface
- JWT tokens for API access

### 📊 Dashboard
- Real-time financial overview
- Income, expenses, savings tracking
- Financial health score calculation
- Interactive charts and visualizations
- Personalized insights and alerts

### 💰 Transaction Management
- Add transactions manually
- Auto-categorization based on description
- CSV import functionality
- Transaction history with filtering and pagination
- Category-based spending analysis

### 🎯 Financial Goals
- Set and track financial goals
- Progress visualization
- Deadline tracking
- Goal completion predictions

### 📈 Advanced Analytics
- ARIMA-based expense forecasting
- Financial health scoring
- Spending pattern analysis
- What-if scenario simulations

### 🤖 AI Assistant
- Natural language financial queries
- Personalized financial advice
- Spending insights and recommendations

### 📋 Budget Management
- Category-based budgets
- Budget alerts and notifications
- Monthly budget tracking
- Overspending warnings

### 📄 Reports
- Monthly financial reports (PDF)
- Custom date range reports
- Category breakdowns
- Export functionality

## 🏗️ Architecture

### Backend Stack
- **Flask** - Web framework
- **SQLAlchemy** - ORM and database management
- **SQLite** - Database (can be switched to PostgreSQL)
- **JWT** - API authentication
- **Pandas** - Data manipulation and analysis
- **Statsmodels** - Statistical modeling and forecasting
- **ReportLab** - PDF report generation

### Frontend
- **Jinja2 Templates** - Server-side rendering
- **Bootstrap 5** - Responsive UI framework
- **Chart.js** - Interactive charts
- **Custom CSS/JS** - Enhanced styling and functionality

## 📁 Project Structure

```
FinancialTwin/
├── app.py                 # Main Flask application
├── models.py              # Database models
├── auth_routes.py         # Authentication API routes
├── transaction_routes.py  # Transaction management API
├── dashboard_routes.py    # Dashboard data API
├── goals_routes.py        # Financial goals API
├── budget_routes.py       # Budget management API
├── templates/             # Jinja2 templates
│   ├── base.html         # Base template
│   ├── login.html        # Login page
│   ├── register.html     # Registration page
│   └── dashboard.html    # Dashboard page
├── static/               # Static files
│   ├── css/style.css     # Custom styles
│   └── js/main.js        # JavaScript functionality
├── requirements.txt      # Python dependencies
├── test_app.py          # Test suite
├── Dockerfile           # Docker configuration
└── docker-compose.yml   # Docker Compose setup
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the root directory:

```env
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key
DATABASE_URL=sqlite:///financial_twin.db
```

### Database
The application uses SQLite by default. To switch to PostgreSQL:

1. Update `DATABASE_URL` in `.env`
2. Install `psycopg2-binary`: `pip install psycopg2-binary`

## 🧪 Testing

Run the test suite:
```bash
pytest test_app.py -v
```

## 🐳 Docker Deployment

### Build and Run with Docker
```bash
# Build the image
docker build -t financial-twin .

# Run the container
docker run -p 5000:5000 financial-twin
```

### Using Docker Compose
```bash
docker-compose up -d
```

## 📊 API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `GET /api/auth/profile` - Get user profile
- `PUT /api/auth/profile` - Update user profile

### Transactions
- `GET /api/transactions/` - Get transactions (with pagination)
- `POST /api/transactions/` - Add transaction
- `POST /api/transactions/import` - Import CSV transactions

### Dashboard
- `GET /api/dashboard/summary` - Dashboard summary
- `GET /api/dashboard/spending-trends` - Spending trends
- `GET /api/dashboard/category-pie` - Category breakdown

### Goals
- `GET /api/goals/` - Get financial goals
- `POST /api/goals/` - Create goal
- `PUT /api/goals/<id>/progress` - Update goal progress

### Budgets
- `GET /api/budgets/` - Get budgets
- `POST /api/budgets/` - Create budget
- `GET /api/budgets/alerts` - Get budget alerts

### Advanced Features
- `GET /api/health-score` - Financial health score
- `GET /api/forecast` - Expense forecasting
- `POST /api/simulate` - Scenario simulation
- `POST /api/chat` - AI chat assistant
- `GET /api/reports/monthly` - Monthly report (PDF)
- `GET /api/insights` - Financial insights

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

If you encounter any issues or have questions:

1. Check the documentation
2. Review the test suite
3. Open an issue on GitHub

---

**Financial Twin** - Your digital financial life management platform 🚀 