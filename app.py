# Student Name: Ivan Tamrakar
# Module: UFCFES-30-1 Web Development and Databases

import os
import pymysql
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect # <-- ADD THIS IMPORT
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'local-development-key')

# Initialize CSRF Protection <-- ADD THIS LINE
csrf = CSRFProtect(app)

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'wh_booking'),
    'cursorclass': pymysql.cursors.DictCursor
}

def get_db():
    return pymysql.connect(**DB_CONFIG)

# --- SECURITY: Custom Decorators for Access Control ---
def login_required(f):
    """Decorator to ensure a user is logged in before accessing a route."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to ensure only Admin users can access a route."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'error')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# --- AUTH ROUTES ---

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handle user registration with secure password hashing and server-side validation."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # --- SERVER-SIDE VALIDATION (Security) ---
        if len(username) < 3:
            flash('Username must be at least 3 characters.', 'error')
            return redirect(url_for('register'))
            
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('register'))
            
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return redirect(url_for('register'))
        # -------------------------------------------
        
        # SECURITY: Hash the password before storing it
        hashed_password = generate_password_hash(password)
        
        db = get_db()
        try:
            with db.cursor() as cursor:
                # SECURITY: Parameterized query (%s) prevents SQL Injection
                cursor.execute(
                    "INSERT INTO Users (username, email, password_hash, role) VALUES (%s, %s, %s, 'standard')",
                    (username, email, hashed_password)
                )
            db.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except pymysql.err.IntegrityError:
            flash('Username or email already exists.', 'error')
        finally:
            db.close()
            
    return render_template('auth/register.html')
            
    

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login and session creation."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        try:
            with db.cursor() as cursor:
                # SECURITY: Parameterized query
                cursor.execute("SELECT * FROM Users WHERE username = %s", (username,))
                user = cursor.fetchone()
                
                # SECURITY: Verify hashed password
                if user and check_password_hash(user['password_hash'], password):
                    session['user_id'] = user['user_id']
                    session['username'] = user['username']
                    session['role'] = user['role']
                    flash(f'Welcome back, {user["username"]}!', 'success')
                    return redirect(url_for('index'))
                else:
                    flash('Invalid username or password.', 'error')
        finally:
            db.close()
            
    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    """Clear session data and log the user out."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Allow users to view their details and update their password."""
    if request.method == 'POST':
        new_password = request.form['new_password']
        hashed_password = generate_password_hash(new_password)
        
        db = get_db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    "UPDATE Users SET password_hash = %s WHERE user_id = %s",
                    (hashed_password, session['user_id'])
                )
            db.commit()
            flash('Password updated successfully!', 'success')
        finally:
            db.close()
            
    return render_template('auth/profile.html')
@app.route('/admin')
@admin_required
def admin_dashboard():
    """Placeholder for the Admin Dashboard (to be fully built later)."""
    return render_template('admin/dashboard.html')

# --- EXISTING ROUTES ---

@app.route('/')
def index():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT c.city_id, c.city_name, c.total_capacity,
                       MAX(CASE WHEN s.season_type = 'peak' THEN s.standard_rate END) AS peak_rate,
                       MAX(CASE WHEN s.season_type = 'off-peak' THEN s.standard_rate END) AS offpeak_rate
                FROM Cities c
                LEFT JOIN SeasonalRates s ON c.city_id = s.city_id
                GROUP BY c.city_id, c.city_name, c.total_capacity
                ORDER BY c.city_name
            """)
            cities = cursor.fetchall()
    finally:
        db.close()
    return render_template('index.html', cities=cities)

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    app.run(debug=True)