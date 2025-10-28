from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import hashlib
import jwt
import os
import sys
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Ensure backend directory is in sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


from db import (
    initDB, register_user, login_user, addExpense,
    viewGroupedExpenses, resetDB, compareMonthExpenses,
    compareYearExpenses, getMonthlyTrend, viewExpensesWithFilter,
    viewExpensesHierarchical, viewExpensesByMonth, viewExpensesByYear,
    get_user_categories, connectDB
)

from ai import categorizeExpense

# Initialize Flask app
app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'change-this-secret-key-in-production')
app.config['JWT_EXPIRATION_HOURS'] = 24

# Initialize database
initDB()

# HELPER FUNCTIONS
def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def generate_token(user_id, username):
    """Generate JWT token"""
    payload = {
        'user_id': user_id,
        'username': username,
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def verify_token(token):
    """Verify JWT token"""
    try:
        return jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
    except:
        return None

def get_current_user():
    """Extract user from Authorization header"""
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None
    try:
        token = auth_header.split(' ')[1]
        return verify_token(token)
    except:
        return None

def require_auth(f):
    """Decorator for protected routes"""
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'error': 'Unauthorized'}), 401
        request.current_user = user
        return f(*args, **kwargs)
    decorated.__name__ = f.__name__
    return decorated

def parse_sms(sms_text):
    """Parse bank SMS to extract transaction details"""
    result = {
        'amount': 0.0,
        'description': '',
        'date': datetime.now().strftime('%Y-%m-%d')
    }
    
    # Extract amount
    amount_patterns = [
        r'Rs\.?\s*([0-9,]+(?:\.\d{1,2})?)',
        r'INR\s*([0-9,]+(?:\.\d{1,2})?)',
        r'₹\s*([0-9,]+(?:\.\d{1,2})?)',
    ]
    
    for pattern in amount_patterns:
        match = re.search(pattern, sms_text, re.IGNORECASE)
        if match:
            amount_str = match.group(1).replace(',', '')
            try:
                result['amount'] = float(amount_str)
                break
            except:
                pass
    
    # Extract date
    date_match = re.search(r'(\d{2})[/-](\d{2})[/-](\d{2,4})', sms_text)
    if date_match:
        day, month, year = date_match.groups()
        if len(year) == 2:
            year = f"20{year}"
        result['date'] = f"{year}-{month}-{day}"
    
    # Extract description
    clean_text = sms_text
    noise_words = ['Sent', 'From', 'To', 'On', 'Debited', 'Credited', 'Paid', 'UPI', 'Rs', 'INR']
    for word in noise_words:
        clean_text = re.sub(f'\\b{word}\\b', '', clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'[.,:;()\[\]{}]', ' ', clean_text)
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
    
    words = [w for w in clean_text.split() if len(w) > 2 and any(c.isalpha() for c in w)]
    result['description'] = ' '.join(words[:5]) or 'Transaction'
    
    return result

# AUTHENTICATION ROUTES
@app.route('/api/auth/register', methods=['POST'])
def api_register():
    """Register new user"""
    try:
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        print(f"\n[REGISTER] Attempting to register user: {username}")
        
        if not username or not password:
            error_msg = 'Username and password are required'
            print(f"[REGISTER ERROR] {error_msg}")
            return jsonify({'error': error_msg}), 400
        
        if len(username) < 3:
            error_msg = 'Username must be at least 3 characters'
            print(f"[REGISTER ERROR] {error_msg}")
            return jsonify({'error': error_msg}), 400
        
        if len(password) < 4:
            error_msg = 'Password must be at least 4 characters'
            print(f"[REGISTER ERROR] {error_msg}")
            return jsonify({'error': error_msg}), 400
        
        print(f"[REGISTER] Hashing password...")
        password_hash = hash_password(password)
        print(f"[REGISTER] Registering user in database...")
        user_id = register_user(username, password_hash)
        
        if not user_id:
            error_msg = 'Username already exists'
            print(f"[REGISTER ERROR] {error_msg}")
            return jsonify({'error': error_msg}), 409
        
        print(f"[REGISTER] User registered with ID: {user_id}, generating token...")
        token = generate_token(user_id, username)
        print(f"[REGISTER] Token generated successfully, type: {type(token)}")
        print(f"[REGISTER] Registration successful!")
        
        return jsonify({
            'success': True,
            'token': token,
            'user': {'id': user_id, 'username': username}
        }), 201
        
    except Exception as e:
        print(f"\n[REGISTER ERROR] Exception occurred: {str(e)}")
        print(f"[REGISTER ERROR] Exception type: {type(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    """Login user"""
    try:
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'error': 'Username and password required'}), 400
        
        password_hash = hash_password(password)
        user_id = login_user(username, password_hash)
        
        if not user_id:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        token = generate_token(user_id, username)
        
        return jsonify({
            'success': True,
            'token': token,
            'user': {'id': user_id, 'username': username}
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/me', methods=['GET'])
@require_auth
def api_me():
    """Get current user"""
    return jsonify({'user': {
        'id': request.current_user['user_id'],
        'username': request.current_user['username']
    }}), 200

# TRANSACTION ROUTES
@app.route('/api/transactions', methods=['GET'])
@require_auth
def get_transactions():
    """Get all transactions with optional filters"""
    try:
        user_id = request.current_user['user_id']
        
        # Get filter parameters
        category = request.args.get('category')
        from_date = request.args.get('from_date')
        to_date = request.args.get('to_date')
        trans_type = request.args.get('type')  # 'income' or 'expense'
        
        conn = connectDB()
        cursor = conn.cursor()
        
        query = """
            SELECT e.id, e.description, e.amount, e.date, c.name as category
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ?
        """
        params = [user_id]
        
        if category:
            query += " AND c.name = ?"
            params.append(category)
        
        if from_date:
            query += " AND e.date >= ?"
            params.append(from_date)
        
        if to_date:
            query += " AND e.date <= ?"
            params.append(to_date)
        
        if trans_type == 'income':
            query += " AND c.name = 'Income'"
        elif trans_type == 'expense':
            query += " AND c.name != 'Income'"
        
        query += " ORDER BY e.date DESC, e.id DESC LIMIT 100"
        
        cursor.execute(query, params)
        transactions = []
        for row in cursor.fetchall():
            transactions.append({
                'id': row[0],
                'description': row[1],
                'amount': row[2],
                'date': row[3],
                'category': row[4],
                'type': 'income' if row[4].lower() == 'income' else 'expense'
            })
        
        conn.close()
        return jsonify({'transactions': transactions}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/transactions', methods=['POST'])
@require_auth
def add_transaction():
    """Add new transaction"""
    try:
        user_id = request.current_user['user_id']
        data = request.json
        
        description = data.get('description', '').strip()
        amount = float(data.get('amount', 0))
        date_str = data.get('date', datetime.now().strftime('%Y-%m-%d'))
        category = data.get('category', '').strip()
        
        if not description or amount <= 0:
            return jsonify({'error': 'Invalid transaction data'}), 400
        
        # Auto-categorize if no category provided
        if not category:
            user_cats = get_user_categories()
            category = categorizeExpense(description, user_cats)
        
        expense_data = {
            'description': description,
            'amount': amount,
            'category': category,
            'date': date_str
        }
        
        addExpense(user_id, expense_data)
        
        return jsonify({
            'success': True,
            'message': 'Transaction added',
            'transaction': {
                'description': description,
                'amount': amount,
                'category': category,
                'date': date_str
            }
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/transactions/parse-sms', methods=['POST'])
@require_auth
def parse_sms_route():
    try:
        data = request.json
        sms_text = data.get('sms', '')
        
        if not sms_text:
            return jsonify({'error': 'SMS text required'}), 400
        
        parsed = parse_sms(sms_text)
        
        # Auto-categorize
        if parsed['description']:
            user_cats = get_user_categories()
            parsed['category'] = categorizeExpense(parsed['description'], user_cats)
        
        return jsonify(parsed), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/transactions/<int:trans_id>', methods=['DELETE'])
@require_auth
def delete_transaction(trans_id):
    try:
        user_id = request.current_user['user_id']
        
        conn = connectDB()
        cursor = conn.cursor()
        
        # Verify ownership
        cursor.execute("SELECT user_id FROM expenses WHERE id = ?", (trans_id,))
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return jsonify({'error': 'Transaction not found'}), 404
        
        if result[0] != user_id:
            conn.close()
            return jsonify({'error': 'Unauthorized'}), 403
        
        cursor.execute("DELETE FROM expenses WHERE id = ?", (trans_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Transaction deleted'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# DASHBOARD ROUTES
@app.route('/api/dashboard/summary', methods=['GET'])
@require_auth
def dashboard_summary():
    #dashboard summary
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        # current month totals
        current_month_start = datetime.now().replace(day=1).strftime('%Y-%m-%d')
        
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN c.name != 'Income' THEN e.amount ELSE 0 END) as expenses,
                SUM(CASE WHEN c.name = 'Income' THEN e.amount ELSE 0 END) as income
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ?
        """, (user_id, current_month_start))
        
        result = cursor.fetchone()
        expenses = result[0] or 0
        income = result[1] or 0
        net_flow = income - expenses
        
        conn.close()
        
        return jsonify({
            'expenses': expenses,
            'income': income,
            'net_flow': net_flow,
            'month': datetime.now().strftime('%B %Y')
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/recent-transactions', methods=['GET'])
@require_auth
def recent_transactions():
    #last 5 transactions
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT e.description, e.amount, e.date, c.name as category
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ?
            ORDER BY e.date DESC, e.id DESC
            LIMIT 5
        """, (user_id,))
        
        transactions = []
        for row in cursor.fetchall():
            transactions.append({
                'description': row[0],
                'amount': row[1],
                'date': row[2],
                'category': row[3],
                'type': 'income' if row[3].lower() == 'income' else 'expense'
            })
        
        conn.close()
        return jsonify({'transactions': transactions}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/top-categories', methods=['GET'])
@require_auth
def top_categories():
    #top categories
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        current_month_start = datetime.now().replace(day=1).strftime('%Y-%m-%d')
        
        # Top expense
        cursor.execute("""
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND c.name != 'Income'
            GROUP BY c.name
            ORDER BY total DESC
            LIMIT 3
        """, (user_id, current_month_start))
        
        top_expenses = [{'category': row[0], 'amount': row[1]} for row in cursor.fetchall()]
        
        # Top income 
        cursor.execute("""
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND c.name = 'Income'
            GROUP BY c.name
            ORDER BY total DESC
            LIMIT 3
        """, (user_id, current_month_start))
        
        top_income = [{'category': row[0], 'amount': row[1]} for row in cursor.fetchall()]
        
        conn.close()
        return jsonify({'expenses': top_expenses, 'income': top_income}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/last-7-days', methods=['GET'])
@require_auth
def last_7_days():
    #daily expenses
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        days_data = []
        for i in range(6, -1, -1):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            
            cursor.execute("""
                SELECT SUM(e.amount)
                FROM expenses e
                JOIN categories c ON e.category_id = c.id
                WHERE e.user_id = ? AND e.date = ? AND c.name != 'Income'
            """, (user_id, date))
            
            result = cursor.fetchone()
            amount = result[0] if result[0] else 0
            
            days_data.append({
                'date': date,
                'amount': amount,
                'day': datetime.strptime(date, '%Y-%m-%d').strftime('%a')
            })
        
        conn.close()
        return jsonify({'days': days_data}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/monthly-trend', methods=['GET'])
@require_auth
def monthly_trend():
    #monthly trends
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        months_data = []
        today = datetime.now()
        
        for i in range(5, -1, -1):
            month_date = today - relativedelta(months=i)
            month_start = month_date.replace(day=1).strftime('%Y-%m-%d')
            next_month = month_date + relativedelta(months=1)
            month_end = (next_month.replace(day=1) - timedelta(days=1)).strftime('%Y-%m-%d')
            
            cursor.execute("""
                SELECT SUM(e.amount)
                FROM expenses e
                JOIN categories c ON e.category_id = c.id
                WHERE e.user_id = ? AND e.date >= ? AND e.date <= ? AND c.name != 'Income'
            """, (user_id, month_start, month_end))
            
            result = cursor.fetchone()
            amount = result[0] if result[0] else 0
            
            months_data.append({
                'month': month_date.strftime('%b %Y'),
                'amount': amount
            })
        
        conn.close()
        return jsonify({'months': months_data}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# CHART & COMPARISON ROUTES
@app.route('/api/charts/month-comparison', methods=['GET'])
@require_auth
def month_comparison():
    #curr vs prev month
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        today = datetime.now()
        current_month_start = today.replace(day=1).strftime('%Y-%m-%d')
        
        prev_month_date = today.replace(day=1) - timedelta(days=1)
        prev_month_start = prev_month_date.replace(day=1).strftime('%Y-%m-%d')
        prev_month_end = prev_month_date.strftime('%Y-%m-%d')
        
        # Curr month by category
        cursor.execute("""
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND c.name != 'Income'
            GROUP BY c.name
        """, (user_id, current_month_start))
        
        current = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Prev month by category
        cursor.execute("""
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND e.date <= ? AND c.name != 'Income'
            GROUP BY c.name
        """, (user_id, prev_month_start, prev_month_end))
        
        previous = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Combine categories
        all_cats = set(current.keys()) | set(previous.keys())
        comparison = []
        
        for cat in all_cats:
            curr_amt = current.get(cat, 0)
            prev_amt = previous.get(cat, 0)
            diff = curr_amt - prev_amt
            pct = (diff / prev_amt * 100) if prev_amt > 0 else 0
            
            comparison.append({
                'category': cat,
                'current': curr_amt,
                'previous': prev_amt,
                'difference': diff,
                'percentage': pct
            })
        
        conn.close()
        return jsonify({
            'current_month': today.strftime('%B %Y'),
            'previous_month': prev_month_date.strftime('%B %Y'),
            'comparison': comparison
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/charts/year-comparison', methods=['GET'])
@require_auth
def year_comparison():
    #year comparison
    try:
        user_id = request.current_user['user_id']
        conn = connectDB()
        cursor = conn.cursor()
        
        today = datetime.now()
        current_year_start = today.replace(month=1, day=1).strftime('%Y-%m-%d')
        prev_year_start = today.replace(year=today.year-1, month=1, day=1).strftime('%Y-%m-%d')
        prev_year_end = today.replace(year=today.year-1, month=12, day=31).strftime('%Y-%m-%d')
        
        # Current year
        cursor.execute("""
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND c.name != 'Income'
            GROUP BY c.name
        """, (user_id, current_year_start))
        
        current = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Previous year
        cursor.execute("""
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND e.date <= ? AND c.name != 'Income'
            GROUP BY c.name
        """, (user_id, prev_year_start, prev_year_end))
        
        previous = {row[0]: row[1] for row in cursor.fetchall()}
        
        all_cats = set(current.keys()) | set(previous.keys())
        comparison = []
        
        for cat in all_cats:
            curr_amt = current.get(cat, 0)
            prev_amt = previous.get(cat, 0)
            diff = curr_amt - prev_amt
            pct = (diff / prev_amt * 100) if prev_amt > 0 else 0
            
            comparison.append({
                'category': cat,
                'current': curr_amt,
                'previous': prev_amt,
                'difference': diff,
                'percentage': pct
            })
        
        conn.close()
        return jsonify({
            'current_year': today.year,
            'previous_year': today.year - 1,
            'comparison': comparison
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/charts/category-breakdown', methods=['GET'])
@require_auth
def category_breakdown():
    #expenses as per category
    try:
        user_id = request.current_user['user_id']
        from_date = request.args.get('from_date', datetime.now().replace(day=1).strftime('%Y-%m-%d'))
        to_date = request.args.get('to_date', datetime.now().strftime('%Y-%m-%d'))
        include_income = request.args.get('include_income', 'false') == 'true'
        
        conn = connectDB()
        cursor = conn.cursor()
        
        query = """
            SELECT c.name, SUM(e.amount) as total
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ? AND e.date >= ? AND e.date <= ?
        """
        
        if not include_income:
            query += " AND c.name != 'Income'"
        
        query += " GROUP BY c.name ORDER BY total DESC"
        
        cursor.execute(query, (user_id, from_date, to_date))
        
        categories = [{'name': row[0], 'amount': row[1]} for row in cursor.fetchall()]
        
        conn.close()
        return jsonify({'categories': categories}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# UTILITY ROUTES
@app.route('/api/categories', methods=['GET'])
@require_auth
def get_categories():
    #all categories
    try:
        categories = get_user_categories()
        return jsonify({'categories': categories}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'healthy', 'time': datetime.now().isoformat()}), 200

# FRONTEND SERVING

@app.route('/')
def serve_frontend():
    """Serve frontend"""
    return send_from_directory('../frontend', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    """Serve static files"""
    return send_from_directory('../frontend', path)

# RUN SERVER

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 Expense Tracker API Server")
    print("=" * 60)
    print(f"📡 Server: http://localhost:5000")
    print(f"📊 Dashboard: http://localhost:5000/")
    print(f"🔧 API Base: http://localhost:5000/api/")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
