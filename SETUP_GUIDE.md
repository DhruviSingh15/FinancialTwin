# Financial Twin - Complete Setup Guide

A comprehensive guide to set up and run the Financial Twin application with both backend and frontend.

## 🏗️ Project Overview

Financial Twin is a digital financial life management platform with:
- **Backend**: Flask API with SQLite database
- **Frontend**: React TypeScript with modern UI
- **Features**: Transaction management, goals, budgets, AI insights, reports

## 📁 Project Structure

```
FinancialTwin/
├── app.py                 # Main Flask application
├── models.py              # Database models
├── auth_routes.py         # Authentication endpoints
├── transaction_routes.py  # Transaction management
├── dashboard_routes.py    # Dashboard data
├── goals_routes.py        # Financial goals
├── budget_routes.py       # Budget management
├── requirements.txt       # Python dependencies
├── test_app.py           # Backend tests
├── frontend/             # React frontend
│   ├── package.json      # Node dependencies
│   ├── src/              # React source code
│   ├── public/           # Static files
│   └── README.md         # Frontend documentation
├── docker-compose.yml    # Docker setup
├── Dockerfile           # Backend container
└── README.md            # Main documentation
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+**
- **Node.js 16+**
- **npm or yarn**

### 1. Backend Setup

```bash
# Navigate to project root
cd FinancialTwin

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Initialize database
python -c "from app import app, db; app.app_context().push(); db.create_all()"

# Run backend server
python app.py
```

The backend will be available at `http://localhost:5000`

### 2. Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install Node.js dependencies
npm install

# Start development server
npm start
```

The frontend will be available at `http://localhost:3000`

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
FLASK_SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-here
DATABASE_URL=sqlite:///financial_twin.db
```

### Database Setup

The application uses SQLite by default. The database file will be created automatically in the `instance/` directory.

## 📊 API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `GET /api/auth/profile` - Get user profile
- `PUT /api/auth/profile` - Update user profile

### Transactions
- `GET /api/transactions` - List transactions
- `POST /api/transactions` - Add transaction
- `PUT /api/transactions/<id>` - Update transaction
- `DELETE /api/transactions/<id>` - Delete transaction
- `POST /api/transactions/import` - Import CSV

### Dashboard
- `GET /api/dashboard/summary` - Financial summary
- `GET /api/health-score` - Financial health score
- `GET /api/insights` - AI insights

### Goals
- `GET /api/goals` - List goals
- `POST /api/goals` - Create goal
- `PUT /api/goals/<id>` - Update goal
- `DELETE /api/goals/<id>` - Delete goal

### Budgets
- `GET /api/budgets` - List budgets
- `POST /api/budgets` - Create budget
- `PUT /api/budgets/<id>` - Update budget
- `DELETE /api/budgets/<id>` - Delete budget

## 🧪 Testing

### Backend Tests

```bash
# Run all tests
python -m pytest test_app.py -v

# Run specific test categories
python -m pytest test_app.py::test_auth -v
python -m pytest test_app.py::test_transactions -v
```

### Frontend Tests

```bash
cd frontend
npm test
```

## 🐳 Docker Deployment

### Using Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Run in background
docker-compose up -d

# Stop services
docker-compose down
```

### Manual Docker Build

```bash
# Build backend image
docker build -t financial-twin-backend .

# Run backend container
docker run -p 5000:5000 financial-twin-backend

# Build frontend image
cd frontend
docker build -t financial-twin-frontend .

# Run frontend container
docker run -p 3000:3000 financial-twin-frontend
```

## 🔍 Troubleshooting

### Common Issues

1. **Port already in use**
   ```bash
   # Find process using port
   lsof -i :5000  # macOS/Linux
   netstat -ano | findstr :5000  # Windows
   
   # Kill process
   kill -9 <PID>
   ```

2. **Database errors**
   ```bash
   # Remove existing database
   rm instance/financial_twin.db
   
   # Recreate database
   python -c "from app import app, db; app.app_context().push(); db.create_all()"
   ```

3. **Frontend build errors**
   ```bash
   cd frontend
   rm -rf node_modules package-lock.json
   npm install
   ```

4. **CORS issues**
   - Ensure backend is running on port 5000
   - Check that frontend proxy is configured correctly
   - Verify API endpoints are accessible

### Dependencies Issues

```bash
# Update Python dependencies
pip install --upgrade -r requirements.txt

# Update Node dependencies
cd frontend
npm update
```

## 📱 Features Overview

### ✅ Implemented Features

- **User Authentication**: JWT-based login/register
- **Transaction Management**: CRUD operations, CSV import
- **Auto-categorization**: Intelligent transaction categorization
- **Dashboard**: Financial overview with charts
- **Financial Health Score**: AI-powered health assessment
- **Goals Management**: Set and track financial goals
- **Budget Management**: Category-based budgets
- **AI Insights**: Automated financial recommendations
- **Reports**: PDF report generation
- **Forecasting**: ARIMA-based financial predictions
- **What-if Simulations**: Financial scenario modeling

### 🚧 Frontend Features

- **Modern UI**: Clean, responsive design
- **Real-time Dashboard**: Live financial data
- **Interactive Charts**: Spending trends and breakdowns
- **Mobile Responsive**: Works on all devices
- **Form Validation**: Client-side validation
- **Toast Notifications**: User feedback
- **Loading States**: Smooth user experience

## 🔐 Security Features

- **JWT Authentication**: Secure token-based auth
- **Password Hashing**: Bcrypt encryption
- **Input Validation**: Server-side validation
- **CORS Protection**: Cross-origin security
- **SQL Injection Prevention**: Parameterized queries

## 📈 Performance

- **Database Indexing**: Optimized queries
- **Pagination**: Efficient data loading
- **Caching**: Reduced API calls
- **Lazy Loading**: Frontend optimization
- **Compression**: Reduced payload size

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the API documentation
3. Check existing issues on GitHub
4. Create a new issue with detailed information

## 🎯 Next Steps

After setup, you can:
1. Create your first account
2. Add some sample transactions
3. Set up financial goals
4. Create budgets
5. Explore the dashboard
6. Generate reports
7. Try the AI chat assistant

Happy financial management! 🚀 