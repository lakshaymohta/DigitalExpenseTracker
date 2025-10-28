# db.py - Multi-User, Time-Series Database Management

import sqlite3
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta  # pip install python-dateutil

DB_NAME = "professional_tracker.db"

# Always use an absolute DB path so the same file is used regardless of CWD
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

def connectDB():
    """Connects to the SQLite database using a fixed absolute path."""
    conn = sqlite3.connect(DB_PATH)
    # Ensure foreign keys are enforced
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
    except Exception:
        pass
    return conn

def initDB():
    #Initialize database
    conn = connectDB()
    cursor = conn.cursor()

    # 1. Users table for authentication
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    """)

    # 2. Categories table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        total_spent REAL DEFAULT 0
    )
    """)

    # 3. Expenses table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL,
        description TEXT,
        category_id INTEGER,
        user_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        FOREIGN KEY (category_id) REFERENCES categories(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    conn.commit()
    conn.close()

# --- User Management Functions ---

def register_user(username: str, password_hash: str) -> Optional[int]:
    """Adds a new user to the database."""
    conn = connectDB()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def login_user(username: str, password_hash: str) -> Optional[int]:
    """Authenticates a user."""
    conn = connectDB()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM users WHERE username=? AND password_hash=?",
        (username, password_hash)
    )
    user_id_row = cursor.fetchone()
    conn.close()
    return user_id_row[0] if user_id_row else None

# --- Utility Functions ---

def findCat(cursor, catName):
    """Finds or creates a category ID."""
    cursor.execute("SELECT id FROM categories WHERE name=?", (catName,))
    row = cursor.fetchone()
    if row:
        return row[0]
    else:
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (catName,))
        return cursor.lastrowid

# --- Expense Management Functions ---

def addExpense(user_id, expense):
    """Adds a new expense and updates the category's total_spent."""
    conn = connectDB()
    cursor = conn.cursor()
    
    desc = expense.get("description", "No description")
    amount = expense.get("amount", 0.0)
    category = expense.get("category", "Other")
    date = expense.get("date", datetime.now().strftime("%Y-%m-%d"))
    catId = findCat(cursor, category)
    
    db_update_amount = amount
    if category.lower() == 'income':
        db_update_amount = -amount
    
    cursor.execute(
        "INSERT INTO expenses (description, amount, category_id, user_id, date) VALUES (?, ?, ?, ?, ?)",
        (desc, amount, catId, user_id, date)
    )
    
    cursor.execute(
        "UPDATE categories SET total_spent = total_spent + ? WHERE id = ?",
        (db_update_amount, catId)
    )
    
    conn.commit()
    conn.close()
    
    transaction_type = "Income" if category.lower() == 'income' else "Expense"
    print(f"✅ {transaction_type} added: {desc} - ₹{amount:.2f} ({category}) on {date}")

def viewGroupedExpenses():
    """Retrieves and prints all expenses grouped by category."""
    conn = connectDB()
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT c.name, e.description, e.amount
    FROM expenses e
    JOIN categories c ON e.category_id = c.id
    ORDER BY c.name
    """)
    rows = cursor.fetchall()
    
    cursor.execute("SELECT name, total_spent FROM categories ORDER BY name")
    totals = cursor.fetchall()
    
    conn.close()
    
    if not rows:
        print("No expenses found.")
        return
    
    grouped_items = {}
    for cat, desc, amt in rows:
        grouped_items.setdefault(cat, []).append((desc, amt))
    
    print("\n📊 Expense Summary (Grouped by Category):\n")
    
    grand_total_spent = 0
    grand_total_income = 0
    
    for cat, total_spent_raw in totals:
        if total_spent_raw > 0 or cat.lower() != 'income':
            grand_total_spent += total_spent_raw
        elif cat.lower() == 'income':
            grand_total_income += abs(total_spent_raw)
        
        if cat in grouped_items:
            items = grouped_items[cat]
            if cat.lower() == 'income':
                print(f"💰 {cat} — Total Income: ₹{abs(total_spent_raw):,.2f} ({len(items)} items)")
            else:
                print(f"🔹 {cat} — Total Expense: ₹{total_spent_raw:,.2f} ({len(items)} items)")
            
            for desc, amt in items:
                print(f" • ₹{amt:>10,.2f} | {desc}")
    
    print("-" * 50)
    print(f"Total Expenses: ₹{grand_total_spent:,.2f} | Total Income: ₹{grand_total_income:,.2f}")
    print(f"Net Flow: ₹{(grand_total_income - grand_total_spent):,.2f}")
    print("-" * 50)

# --- HIERARCHICAL VIEW ---

def viewExpensesHierarchical(user_id):
    """View all expenses organized hierarchically: Year -> Month -> Category -> Items"""
    conn = connectDB()
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT c.name, e.description, e.amount, e.date
    FROM expenses e
    JOIN categories c ON e.category_id = c.id
    WHERE e.user_id = ?
    ORDER BY e.date DESC, c.name
    """, (user_id,))
    rows = cursor.fetchall()
    
    conn.close()
    
    if not rows:
        print("\n❌ No expenses found.")
        return
    
    # Organize data: year -> month -> category -> [(desc, amt, date)]
    hierarchy = {}
    
    for cat, desc, amt, date_str in rows:
        year = date_str[:4]
        month = date_str[5:7]
        
        if year not in hierarchy:
            hierarchy[year] = {}
        if month not in hierarchy[year]:
            hierarchy[year][month] = {}
        if cat not in hierarchy[year][month]:
            hierarchy[year][month][cat] = []
        
        hierarchy[year][month][cat].append((desc, amt, date_str))
    
    print("\n" + "=" * 80)
    print("📊 EXPENSE SUMMARY - HIERARCHICAL VIEW")
    print("=" * 80)
    
    for year in sorted(hierarchy.keys(), reverse=True):
        print(f"\n{'█' * 80}")
        print(f"📅 YEAR: {year}")
        print(f"{'█' * 80}")
        
        for month in sorted(hierarchy[year].keys(), reverse=True):
            month_name = datetime.strptime(f"{year}-{month}-01", "%Y-%m-%d").strftime("%B")
            
            print(f"\n  {'▓' * 70}")
            print(f"  📆 {month_name.upper()} {year}")
            print(f"  {'▓' * 70}")
            
            month_total_expenses = 0
            month_total_income = 0
            
            for cat in sorted(hierarchy[year][month].keys()):
                items = hierarchy[year][month][cat]
                cat_total = sum(amt for _, amt, _ in items)
                
                if cat.lower() == 'income':
                    print(f"\n    💰 {cat} — Total: ₹{cat_total:,.2f} ({len(items)} items)")
                    month_total_income += cat_total
                else:
                    print(f"\n    🔹 {cat} — Total: ₹{cat_total:,.2f} ({len(items)} items)")
                    month_total_expenses += cat_total
                
                for desc, amt, date_str in items:
                    print(f"       • ₹{amt:>10,.2f} | {desc:30} | {date_str}")
            
            print(f"\n  {'-' * 70}")
            print(f"    Month Total - Expenses: ₹{month_total_expenses:,.2f} | Income: ₹{month_total_income:,.2f}")
            print(f"    Net Flow: ₹{(month_total_income - month_total_expenses):,.2f}")
            print(f"  {'-' * 70}")
    
    print("\n" + "=" * 80)

# --- FILTERED VIEW FUNCTIONS ---

def viewExpensesByMonth(user_id, year, month):
    """View expenses grouped by category for a specific month."""
    conn = connectDB()
    cursor = conn.cursor()
    
    date_prefix = f"{year}-{month:02d}"
    
    cursor.execute("""
    SELECT c.name, e.description, e.amount, e.date
    FROM expenses e
    JOIN categories c ON e.category_id = c.id
    WHERE e.user_id = ?
    AND e.date LIKE ?
    ORDER BY c.name, e.date
    """, (user_id, f"{date_prefix}%"))
    rows = cursor.fetchall()
    
    conn.close()
    
    if not rows:
        print(f"\n❌ No expenses found for {datetime(year, month, 1).strftime('%B %Y')}")
        return
    
    grouped_items = {}
    category_totals = {}
    
    for cat, desc, amt, date in rows:
        grouped_items.setdefault(cat, []).append((desc, amt, date))
        category_totals[cat] = category_totals.get(cat, 0) + amt
    
    print(f"\n📊 Expense Summary - {datetime(year, month, 1).strftime('%B %Y')}\n")
    
    total_expenses = 0
    total_income = 0
    
    for cat in sorted(grouped_items.keys()):
        items = grouped_items[cat]
        cat_total = category_totals[cat]
        
        if cat.lower() == 'income':
            print(f"💰 {cat} — Total: ₹{cat_total:,.2f} ({len(items)} items)")
            total_income += cat_total
        else:
            print(f"🔹 {cat} — Total: ₹{cat_total:,.2f} ({len(items)} items)")
            total_expenses += cat_total
        
        for desc, amt, date in items:
            print(f"   • ₹{amt:>10,.2f} | {desc:30} | {date}")
    
    print("-" * 70)
    print(f"Total Expenses: ₹{total_expenses:,.2f} | Total Income: ₹{total_income:,.2f}")
    print(f"Net Flow: ₹{(total_income - total_expenses):,.2f}")
    print("-" * 70)

def viewExpensesByYear(user_id, year):
    """View expenses grouped by category for a specific year."""
    conn = connectDB()
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT c.name, e.description, e.amount, e.date
    FROM expenses e
    JOIN categories c ON e.category_id = c.id
    WHERE e.user_id = ?
    AND e.date LIKE ?
    ORDER BY c.name, e.date
    """, (user_id, f"{year}%"))
    rows = cursor.fetchall()
    
    conn.close()
    
    if not rows:
        print(f"\n❌ No expenses found for year {year}")
        return
    
    grouped_items = {}
    category_totals = {}
    
    for cat, desc, amt, date in rows:
        grouped_items.setdefault(cat, []).append((desc, amt, date))
        category_totals[cat] = category_totals.get(cat, 0) + amt
    
    print(f"\n📊 Expense Summary - Year {year}\n")
    
    total_expenses = 0
    total_income = 0
    
    for cat in sorted(grouped_items.keys()):
        items = grouped_items[cat]
        cat_total = category_totals[cat]
        
        if cat.lower() == 'income':
            print(f"💰 {cat} — Total: ₹{cat_total:,.2f} ({len(items)} items)")
            total_income += cat_total
        else:
            print(f"🔹 {cat} — Total: ₹{cat_total:,.2f} ({len(items)} items)")
            total_expenses += cat_total
        
        for desc, amt, date in items:
            print(f"   • ₹{amt:>10,.2f} | {desc:30} | {date}")
    
    print("-" * 70)
    print(f"Total Expenses: ₹{total_expenses:,.2f} | Total Income: ₹{total_income:,.2f}")
    print(f"Net Flow: ₹{(total_income - total_expenses):,.2f}")
    print("-" * 70)

def viewExpensesWithFilter(user_id):
    """Interactive menu to view expenses by time period."""
    print("\n===== 📅 VIEW EXPENSES BY TIME PERIOD =====")
    print("1️⃣  View All Expenses (Hierarchical: Year > Month > Category)")
    print("2️⃣  View Expenses by Specific Month")
    print("3️⃣  View Expenses by Specific Year")
    print("4️⃣  Back to Main Menu")
    
    choice = input("Enter your choice: ").strip()
    
    if choice == "1":
        viewExpensesHierarchical(user_id)
    elif choice == "2":
        try:
            year = int(input("Enter year (e.g., 2025): ").strip())
            month = int(input("Enter month (1-12): ").strip())
            if 1 <= month <= 12:
                viewExpensesByMonth(user_id, year, month)
            else:
                print("❌ Invalid month. Please enter 1-12.")
        except ValueError:
            print("❌ Invalid input. Please enter numbers only.")
    elif choice == "3":
        try:
            year = int(input("Enter year (e.g., 2025): ").strip())
            viewExpensesByYear(user_id, year)
        except ValueError:
            print("❌ Invalid input. Please enter a valid year.")
    elif choice == "4":
        return
    else:
        print("❌ Invalid choice.")

# --- COMPARISON FUNCTIONS ---

def compareMonthExpenses(user_id):
    """Compare current month's expenses with previous month."""
    conn = connectDB()
    cursor = conn.cursor()
    
    today = datetime.now()
    current_month_start = today.replace(day=1).strftime("%Y-%m-%d")
    
    prev_month_date = today.replace(day=1) - timedelta(days=1)
    prev_month_start = prev_month_date.replace(day=1).strftime("%Y-%m-%d")
    prev_month_end = prev_month_date.strftime("%Y-%m-%d")
    
    cursor.execute("""
        SELECT c.name, SUM(e.amount) as total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = ? 
        AND e.date >= ?
        AND c.name != 'Income'
        GROUP BY c.name
    """, (user_id, current_month_start))
    current_month_data = {row[0]: row[1] for row in cursor.fetchall()}
    
    cursor.execute("""
        SELECT c.name, SUM(e.amount) as total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = ? 
        AND e.date >= ? AND e.date <= ?
        AND c.name != 'Income'
        GROUP BY c.name
    """, (user_id, prev_month_start, prev_month_end))
    prev_month_data = {row[0]: row[1] for row in cursor.fetchall()}
    
    conn.close()
    
    print(f"\n📊 Month-over-Month Expense Comparison")
    print(f"Current Month: {today.strftime('%B %Y')}")
    print(f"Previous Month: {prev_month_date.strftime('%B %Y')}")
    print("-" * 70)
    
    all_categories = set(current_month_data.keys()) | set(prev_month_data.keys())
    
    current_total = 0
    prev_total = 0
    
    for category in sorted(all_categories):
        current = current_month_data.get(category, 0)
        previous = prev_month_data.get(category, 0)
        
        current_total += current
        prev_total += previous
        
        if previous == 0 and current > 0:
            change = "NEW"
            percentage = "N/A"
        elif previous == 0:
            change = "UNCHANGED"
            percentage = "0%"
        else:
            diff = current - previous
            pct = (diff / previous) * 100
            change = f"{'↑' if diff > 0 else '↓'} ₹{abs(diff):,.2f}"
            percentage = f"{pct:+.1f}%"
        
        print(f"{category:20} | Current: ₹{current:>10,.2f} | Prev: ₹{previous:>10,.2f} | {change:15} ({percentage})")
    
    print("-" * 70)
    total_diff = current_total - prev_total
    total_pct = (total_diff / prev_total * 100) if prev_total > 0 else 0
    print(f"{'TOTAL':20} | Current: ₹{current_total:>10,.2f} | Prev: ₹{prev_total:>10,.2f} | {'↑' if total_diff > 0 else '↓'} ₹{abs(total_diff):,.2f} ({total_pct:+.1f}%)")
    print("-" * 70)

def compareYearExpenses(user_id):
    """Compare current year's expenses with previous year."""
    conn = connectDB()
    cursor = conn.cursor()
    
    today = datetime.now()
    current_year_start = today.replace(month=1, day=1).strftime("%Y-%m-%d")
    prev_year_start = today.replace(year=today.year-1, month=1, day=1).strftime("%Y-%m-%d")
    prev_year_end = today.replace(year=today.year-1, month=12, day=31).strftime("%Y-%m-%d")
    
    cursor.execute("""
        SELECT c.name, SUM(e.amount) as total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = ? 
        AND e.date >= ?
        AND c.name != 'Income'
        GROUP BY c.name
    """, (user_id, current_year_start))
    current_year_data = {row[0]: row[1] for row in cursor.fetchall()}
    
    cursor.execute("""
        SELECT c.name, SUM(e.amount) as total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = ? 
        AND e.date >= ? AND e.date <= ?
        AND c.name != 'Income'
        GROUP BY c.name
    """, (user_id, prev_year_start, prev_year_end))
    prev_year_data = {row[0]: row[1] for row in cursor.fetchall()}
    
    conn.close()
    
    print(f"\n📊 Year-over-Year Expense Comparison")
    print(f"Current Year: {today.year}")
    print(f"Previous Year: {today.year - 1}")
    print("-" * 70)
    
    all_categories = set(current_year_data.keys()) | set(prev_year_data.keys())
    
    current_total = 0
    prev_total = 0
    
    for category in sorted(all_categories):
        current = current_year_data.get(category, 0)
        previous = prev_year_data.get(category, 0)
        
        current_total += current
        prev_total += previous
        
        if previous == 0 and current > 0:
            change = "NEW"
            percentage = "N/A"
        elif previous == 0:
            change = "UNCHANGED"
            percentage = "0%"
        else:
            diff = current - previous
            pct = (diff / previous) * 100
            change = f"{'↑' if diff > 0 else '↓'} ₹{abs(diff):,.2f}"
            percentage = f"{pct:+.1f}%"
        
        print(f"{category:20} | Current: ₹{current:>10,.2f} | Prev: ₹{previous:>10,.2f} | {change:15} ({percentage})")
    
    print("-" * 70)
    total_diff = current_total - prev_total
    total_pct = (total_diff / prev_total * 100) if prev_total > 0 else 0
    print(f"{'TOTAL':20} | Current: ₹{current_total:>10,.2f} | Prev: ₹{prev_total:>10,.2f} | {'↑' if total_diff > 0 else '↓'} ₹{abs(total_diff):,.2f} ({total_pct:+.1f}%)")
    print("-" * 70)

def getMonthlyTrend(user_id, num_months=6):
    """Get monthly expense trend for the last N months."""
    conn = connectDB()
    cursor = conn.cursor()
    
    print(f"\n📈 Monthly Expense Trend (Last {num_months} Months)")
    print("-" * 50)
    
    today = datetime.now()
    
    for i in range(num_months - 1, -1, -1):
        month_date = today - relativedelta(months=i)
        month_start = month_date.replace(day=1).strftime("%Y-%m-%d")
        
        next_month = month_date + relativedelta(months=1)
        month_end = (next_month.replace(day=1) - timedelta(days=1)).strftime("%Y-%m-%d")
        
        cursor.execute("""
            SELECT SUM(e.amount)
            FROM expenses e
            JOIN categories c ON e.category_id = c.id
            WHERE e.user_id = ?
            AND e.date >= ? AND e.date <= ?
            AND c.name != 'Income'
        """, (user_id, month_start, month_end))
        
        total = cursor.fetchone()[0] or 0
        
        bar_length = int(total / 1000) if total > 0 else 0
        bar = "█" * min(bar_length, 50)
        
        print(f"{month_date.strftime('%b %Y'):12} | ₹{total:>10,.2f} | {bar}")
    
    print("-" * 50)
    conn.close()

# --- Other Functions ---

def get_user_categories(user_id=None):
    """Returns a list of all categories."""
    conn = connectDB()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM categories ORDER BY name")
    categories = [row[0] for row in cursor.fetchall()]
    conn.close()
    return categories

def resetDB():
    """Drops all tables and re-initializes them."""
    conn = connectDB()
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS expenses")
    cursor.execute("DROP TABLE IF EXISTS categories")
    conn.commit()
    conn.close()
    initDB()
    print("🧹 Database reset complete and tables re-initialized.")
