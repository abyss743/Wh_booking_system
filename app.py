# Student Name: Ivan Tamrakar
# Module: UFCFES-30-1 Web Development and Databases

import os
import re
import uuid
from datetime import datetime, timedelta
from functools import wraps

import pymysql
from pymysql.constants import FIELD_TYPE
from pymysql.converters import conversions
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'local-development-key')

csrf = CSRFProtect(app)

EXCHANGE_RATES = {'GBP': 1.0, 'USD': 1.27, 'EUR': 1.17}

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'wh_booking'),
    'cursorclass': pymysql.cursors.DictCursor,
    'conv': {
        **conversions,
        FIELD_TYPE.DECIMAL: float,
        FIELD_TYPE.NEWDECIMAL: float,
    }
}

def get_db():
    return pymysql.connect(**DB_CONFIG)

# --- SECURITY: Custom Decorators for Access Control ---

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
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
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if len(username) < 3:
            flash('Username must be at least 3 characters.', 'error')
            return redirect(url_for('register'))
        
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash('Please enter a valid email address.', 'error')
            return redirect(url_for('register'))
            
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('register'))
            
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        
        db = get_db()
        try:
            with db.cursor() as cursor:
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
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        try:
            with db.cursor() as cursor:
                cursor.execute("SELECT * FROM Users WHERE username = %s", (username,))
                user = cursor.fetchone()
                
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
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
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

# ================= ADMIN DASHBOARD =================

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin landing page with live statistics pulled from the database."""
    db = get_db()
    stats = {}
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM Cities")
            stats['cities'] = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) AS total FROM Users WHERE role = 'standard'")
            stats['users'] = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) AS total FROM Rooms")
            stats['rooms'] = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) AS total FROM Bookings WHERE status = 'confirmed'")
            stats['bookings'] = cursor.fetchone()['total']
            cursor.execute("SELECT COALESCE(SUM(total_price), 0) AS revenue FROM Bookings WHERE status = 'confirmed'")
            stats['revenue'] = float(cursor.fetchone()['revenue'])
    finally:
        db.close()
    return render_template('admin/dashboard.html', stats=stats)
@app.route('/admin/reports')
@admin_required
def admin_reports():
    """Generate analytical reports for the admin dashboard."""
    db = get_db()
    monthly_revenue = []
    top_destinations = []
    top_customers = []
    occupancy = {'available': 0, 'booked': 0}

    try:
        with db.cursor() as cursor:
            # 1. Monthly Revenue (Last 12 months)
            cursor.execute("""
                SELECT DATE_FORMAT(booking_date, '%b %Y') AS month, 
                       SUM(total_price) AS revenue
                FROM Bookings 
                WHERE status = 'confirmed'
                GROUP BY DATE_FORMAT(booking_date, '%Y-%m')
                ORDER BY booking_date DESC
                LIMIT 12
            """)
            monthly_revenue = cursor.fetchall()

            # 2. Top 5 Destinations by Revenue
            cursor.execute("""
                SELECT c.city_name, SUM(b.total_price) AS revenue, COUNT(b.booking_id) AS bookings
                FROM Bookings b
                JOIN Cities c ON b.city_id = c.city_id
                WHERE b.status = 'confirmed'
                GROUP BY c.city_id
                ORDER BY revenue DESC
                LIMIT 5
            """)
            top_destinations = cursor.fetchall()

            # 3. Top 5 Customers by Spending
            cursor.execute("""
                SELECT u.username, u.email, SUM(b.total_price) AS spent, COUNT(b.booking_id) AS trips
                FROM Bookings b
                JOIN Users u ON b.user_id = u.user_id
                WHERE b.status = 'confirmed'
                GROUP BY u.user_id
                ORDER BY spent DESC
                LIMIT 5
            """)
            top_customers = cursor.fetchall()

            # 4. Room Occupancy Stats
            cursor.execute("SELECT status, COUNT(*) AS count FROM Rooms GROUP BY status")
            stats = cursor.fetchall()
            for row in stats:
                if row['status'] == 'available':
                    occupancy['available'] = row['count']
                elif row['status'] == 'booked':
                    occupancy['booked'] = row['count']
    finally:
        db.close()

    # Calculate max revenue for the CSS bar chart scaling
    max_rev = max([r['revenue'] for r in monthly_revenue]) if monthly_revenue else 1

    return render_template('admin/reports.html', 
                           monthly_revenue=monthly_revenue, 
                           top_destinations=top_destinations, 
                           top_customers=top_customers, 
                           occupancy=occupancy,
                           max_rev=max_rev)


# ---------- MANAGE DESTINATIONS (HOTELS) ----------

@app.route('/admin/cities')
@admin_required
def admin_cities():
    """List all destinations with edit/delete actions."""
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT c.*, 
                       MAX(CASE WHEN s.season_type='peak' THEN s.standard_rate END) AS peak_rate,
                       MAX(CASE WHEN s.season_type='off-peak' THEN s.standard_rate END) AS offpeak_rate
                FROM Cities c
                LEFT JOIN SeasonalRates s ON c.city_id = s.city_id
                GROUP BY c.city_id
                ORDER BY c.city_name
            """)
            cities = cursor.fetchall()
    finally:
        db.close()
    return render_template('admin/cities.html', cities=cities)


@app.route('/admin/cities/add', methods=['POST'])
@admin_required
def admin_add_city():
    """Create a new destination with its peak and off-peak rates."""
    city_name = request.form.get('city_name', '').strip()
    capacity = int(request.form.get('total_capacity', 0))
    peak = float(request.form.get('peak_rate', 0))
    offpeak = float(request.form.get('offpeak_rate', 0))

    if not city_name or capacity <= 0:
        flash('City name and a positive capacity are required.', 'error')
        return redirect(url_for('admin_cities'))

    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                "INSERT INTO Cities (city_name, total_capacity) VALUES (%s, %s)",
                (city_name, capacity)
            )
            new_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO SeasonalRates (city_id, season_type, standard_rate) VALUES (%s, 'peak', %s)",
                (new_id, peak)
            )
            cursor.execute(
                "INSERT INTO SeasonalRates (city_id, season_type, standard_rate) VALUES (%s, 'off-peak', %s)",
                (new_id, offpeak)
            )
        db.commit()
        flash(f'Destination "{city_name}" added successfully.', 'success')
    except pymysql.err.IntegrityError:
        flash('A city with that name already exists.', 'error')
    finally:
        db.close()
    return redirect(url_for('admin_cities'))


@app.route('/admin/cities/update', methods=['POST'])
@admin_required
def admin_update_city():
    """Update an existing destination and its seasonal rates."""
    city_id = int(request.form.get('city_id'))
    city_name = request.form.get('city_name', '').strip()
    capacity = int(request.form.get('total_capacity', 0))
    peak = float(request.form.get('peak_rate', 0))
    offpeak = float(request.form.get('offpeak_rate', 0))

    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                "UPDATE Cities SET city_name = %s, total_capacity = %s WHERE city_id = %s",
                (city_name, capacity, city_id)
            )
            cursor.execute(
                "UPDATE SeasonalRates SET standard_rate = %s WHERE city_id = %s AND season_type = 'peak'",
                (peak, city_id)
            )
            cursor.execute(
                "UPDATE SeasonalRates SET standard_rate = %s WHERE city_id = %s AND season_type = 'off-peak'",
                (offpeak, city_id)
            )
        db.commit()
        flash('Destination updated successfully.', 'success')
    except Exception as e:
        flash(f'Update failed: {str(e)}', 'error')
    finally:
        db.close()
    return redirect(url_for('admin_cities'))


@app.route('/admin/cities/delete/<int:city_id>', methods=['POST'])
@admin_required
def admin_delete_city(city_id):
    """Delete a destination. ON DELETE CASCADE removes related rooms/rates."""
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT city_name FROM Cities WHERE city_id = %s", (city_id,))
            city = cursor.fetchone()
            if city:
                cursor.execute("DELETE FROM Cities WHERE city_id = %s", (city_id,))
                db.commit()
                flash(f'Destination "{city["city_name"]}" and all linked rooms/rates deleted.', 'info')
            else:
                flash('Destination not found.', 'error')
    finally:
        db.close()
    return redirect(url_for('admin_cities'))


# ---------- MANAGE EXCHANGE RATES ----------

@app.route('/admin/currencies', methods=['GET', 'POST'])
@admin_required
def admin_currencies():
    """View and update exchange rates (stored in a simple table)."""
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM Currencies ORDER BY code")
            rates = cursor.fetchall()
    finally:
        db.close()

    if request.method == 'POST':
        code = request.form.get('code')
        rate = float(request.form.get('rate', 1.0))
        db = get_db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    "UPDATE Currencies SET rate = %s WHERE code = %s",
                    (rate, code)
                )
            db.commit()
            flash(f'{code} exchange rate updated to {rate}.', 'success')
        finally:
            db.close()
        return redirect(url_for('admin_currencies'))

    return render_template('admin/currencies.html', rates=rates)


# ---------- MANAGE USERS ----------

@app.route('/admin/users')
@admin_required
def admin_users():
    """List all registered users with role and booking counts."""
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT u.*, COUNT(b.booking_id) AS booking_count
                FROM Users u
                LEFT JOIN Bookings b ON u.user_id = b.user_id
                GROUP BY u.user_id
                ORDER BY u.created_at DESC
            """)
            users = cursor.fetchall()
    finally:
        db.close()
    return render_template('admin/users.html', users=users)


@app.route('/admin/users/role', methods=['POST'])
@admin_required
def admin_update_role():
    """Promote or demote a user between standard and admin."""
    user_id = int(request.form.get('user_id'))
    new_role = request.form.get('role')

    if new_role not in ('standard', 'admin'):
        flash('Invalid role.', 'error')
        return redirect(url_for('admin_users'))

    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("UPDATE Users SET role = %s WHERE user_id = %s", (new_role, user_id))
        db.commit()
        flash('User role updated.', 'success')
    finally:
        db.close()
    return redirect(url_for('admin_users'))


@app.route('/admin/users/reset-password', methods=['POST'])
@admin_required
def admin_reset_password():
    """Admin resets another user's password (hashed, never plain text)."""
    user_id = int(request.form.get('user_id'))
    new_password = request.form.get('new_password', '')

    if len(new_password) < 6:
        flash('Password must be at least 6 characters.', 'error')
        return redirect(url_for('admin_users'))

    hashed = generate_password_hash(new_password)
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("UPDATE Users SET password_hash = %s WHERE user_id = %s", (hashed, user_id))
        db.commit()
        flash('Password reset successfully.', 'success')
    finally:
        db.close()
    return redirect(url_for('admin_users'))


# ---------- MANAGE ROOM STATUS ----------

@app.route('/admin/rooms')
@admin_required
def admin_rooms():
    """List rooms for a selected city with status toggles."""
    city_id = request.args.get('city_id', type=int)
    db = get_db()
    cities = []
    rooms = []
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT city_id, city_name FROM Cities ORDER BY city_name")
            cities = cursor.fetchall()
            if city_id:
                cursor.execute("""
                    SELECT r.*, rt.type_name
                    FROM Rooms r
                    JOIN RoomTypes rt ON r.type_id = rt.type_id
                    WHERE r.city_id = %s
                    ORDER BY rt.type_name, r.room_number
                """, (city_id,))
                rooms = cursor.fetchall()
    finally:
        db.close()
    return render_template('admin/rooms.html', cities=cities, rooms=rooms, selected_city=city_id)


@app.route('/admin/rooms/status', methods=['POST'])
@admin_required
def admin_update_room_status():
    """Toggle a room between available and booked."""
    room_id = int(request.form.get('room_id'))
    new_status = request.form.get('status')
    city_id = request.form.get('city_id')

    if new_status not in ('available', 'booked'):
        flash('Invalid status.', 'error')
    else:
        db = get_db()
        try:
            with db.cursor() as cursor:
                cursor.execute("UPDATE Rooms SET status = %s WHERE room_id = %s", (new_status, room_id))
            db.commit()
            flash(f'Room marked as {new_status}.', 'success')
        finally:
            db.close()
    return redirect(url_for('admin_rooms', city_id=city_id))

# --- PUBLIC ROUTES ---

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
            cursor.execute("SELECT feature_name, icon FROM Features ORDER BY feature_id")
            features = cursor.fetchall()
    finally:
        db.close()
    return render_template('index.html', cities=cities, features=features)
@app.route('/destination/<int:city_id>')
def destination(city_id):
    """Dynamic page showing a city's rates, room-type breakdown with live availability, and features."""
    db = get_db()
    city = None
    rooms = []
    try:
        with db.cursor() as cursor:
            # STEP 1: Fetch the city details FIRST
            cursor.execute("""
                SELECT c.*, 
                       MAX(CASE WHEN s.season_type='peak' THEN s.standard_rate END) AS peak_rate,
                       MAX(CASE WHEN s.season_type='off-peak' THEN s.standard_rate END) AS offpeak_rate
                FROM Cities c
                LEFT JOIN SeasonalRates s ON c.city_id = s.city_id
                WHERE c.city_id = %s
                GROUP BY c.city_id, c.city_name, c.total_capacity
            """, (city_id,))
            city = cursor.fetchone()

            # STEP 2: If city doesn't exist, redirect
            if not city:
                flash('Destination not found.', 'error')
                return redirect(url_for('index'))

            # STEP 3: Fetch room types with availability and features (using subquery to avoid duplication)
            cursor.execute("""
                SELECT rt.type_id, rt.type_name, rt.max_guests, rt.price_multiplier,
                       COUNT(r.room_id) AS total,
                       SUM(CASE WHEN r.status = 'available' THEN 1 ELSE 0 END) AS available,
                       (SELECT GROUP_CONCAT(f.feature_name ORDER BY f.feature_name SEPARATOR ', ')
                        FROM RoomTypeFeatures rtf
                        JOIN Features f ON rtf.feature_id = f.feature_id
                        WHERE rtf.type_id = rt.type_id) AS features
                FROM RoomTypes rt
                LEFT JOIN Rooms r ON rt.type_id = r.type_id AND r.city_id = %s
                GROUP BY rt.type_id, rt.type_name, rt.max_guests, rt.price_multiplier
                ORDER BY rt.type_id
            """, (city_id,))
            rooms = cursor.fetchall()
    finally:
        db.close()

    return render_template('destination.html', city=city, rooms=rooms)

@app.route('/about')
def about():
    return render_template('about.html')

# --- SEARCH & BOOKING ROUTES ---

@app.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        city_id = request.form.get('city_id')
        check_in_str = request.form.get('check_in')
        check_out_str = request.form.get('check_out')
        room_type = request.form.get('room_type')
        num_guests = int(request.form.get('num_guests', 0))
        currency = request.form.get('currency', 'GBP')

        try:
            check_in = datetime.strptime(check_in_str, '%Y-%m-%d').date()
            check_out = datetime.strptime(check_out_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format. Please use the date picker.', 'error')
            return redirect(url_for('search'))

        today = datetime.now().date()
        nights = (check_out - check_in).days
        
        if nights <= 0:
            flash('Check-out date must be after check-in date.', 'error')
            return redirect(url_for('search'))
        if nights > 30:
            flash('Maximum stay is 30 days. Please make separate bookings.', 'error')
            return redirect(url_for('search'))
        if (check_in - today).days > 90:
            flash('Bookings can only be made up to 3 months (90 days) in advance.', 'error')
            return redirect(url_for('search'))
        if num_guests < 1:
            flash('At least 1 guest is required.', 'error')
            return redirect(url_for('search'))

        month = check_in.month
        if month in [4, 5, 6, 7, 8, 11, 12]:
            season = 'peak'
        else:
            season = 'off-peak'

        db = get_db()
        base_rate = 0.0
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    "SELECT standard_rate FROM SeasonalRates WHERE city_id = %s AND season_type = %s",
                    (city_id, season)
                )
                rate_data = cursor.fetchone()
                base_rate = float(rate_data['standard_rate']) if rate_data else 0.0
        finally:
            db.close()

        price_per_night = 0.0
        if room_type == 'standard':
            if num_guests > 1:
                flash('Standard rooms can only accommodate 1 guest.', 'error')
                return redirect(url_for('search'))
            price_per_night = base_rate
        elif room_type == 'double':
            if num_guests > 2:
                flash('Double rooms can accommodate a maximum of 2 guests.', 'error')
                return redirect(url_for('search'))
            price_per_night = (base_rate * 1.20)
            if num_guests == 2:
                price_per_night += (base_rate * 0.10)
        elif room_type == 'family':
            if num_guests > 4:
                flash('Family rooms can accommodate a maximum of 4 guests.', 'error')
                return redirect(url_for('search'))
            price_per_night = base_rate * 1.50
        else:
            flash('Invalid room type selected.', 'error')
            return redirect(url_for('search'))

        total_gbp = price_per_night * nights
        db2 = get_db()
        try:
            with db2.cursor() as c2:
                c2.execute("SELECT rate, symbol FROM Currencies WHERE code = %s", (currency,))
                cur = c2.fetchone()
                exchange_rate = float(cur['rate']) if cur else 1.0
                symbol = cur['symbol'] if cur else '£'
        finally:
            db2.close()
        total_converted = total_gbp * exchange_rate

        return render_template('results.html', 
                               city_id=city_id, check_in=check_in_str, check_out=check_out_str,
                               room_type=room_type, num_guests=num_guests, currency=currency,
                               symbol=symbol, total=total_converted, nights=nights, season=season)

    db = get_db()
    cities = []
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT city_id, city_name FROM Cities ORDER BY city_name")
            cities = cursor.fetchall()
    finally:
        db.close()
    preselected_city = request.args.get('city_id', type=int)
    return render_template('search.html', cities=cities, selected_city=preselected_city)

@app.route('/seed-rooms')
def seed_rooms():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT city_id, total_capacity FROM Cities")
            cities = cursor.fetchall()
            
            for city in cities:
                city_id = city['city_id']
                capacity = city['total_capacity']
                
                std_count = int(capacity * 0.30)
                dbl_count = int(capacity * 0.50)
                fam_count = capacity - std_count - dbl_count
                
                for i in range(1, std_count + 1):
                    cursor.execute("INSERT INTO Rooms (city_id, type_id, room_number, status) VALUES (%s, 1, %s, 'available')", 
                                   (city_id, f"S{i:03d}"))
                for i in range(1, dbl_count + 1):
                    cursor.execute("INSERT INTO Rooms (city_id, type_id, room_number, status) VALUES (%s, 2, %s, 'available')", 
                                   (city_id, f"D{i:03d}"))
                for i in range(1, fam_count + 1):
                    cursor.execute("INSERT INTO Rooms (city_id, type_id, room_number, status) VALUES (%s, 3, %s, 'available')", 
                                   (city_id, f"F{i:03d}"))
        db.commit()
        flash('Rooms seeded successfully for all cities!', 'success')
    except Exception as e:
        flash(f'Error seeding rooms: {str(e)}', 'error')
    finally:
        db.close()
    return redirect(url_for('index'))

@app.route('/book', methods=['POST'])
@login_required
def book():
    city_id = request.form.get('city_id')
    check_in_str = request.form.get('check_in')
    check_out_str = request.form.get('check_out')
    room_type = request.form.get('room_type')
    num_guests = int(request.form.get('num_guests'))
    currency = request.form.get('currency')
    base_total = float(request.form.get('base_total'))

    check_in = datetime.strptime(check_in_str, '%Y-%m-%d').date()
    today = datetime.now().date()
    
    days_in_advance = (check_in - today).days
    discount_percent = 0.0
    
    if 80 <= days_in_advance <= 90:
        discount_percent = 30.0
    elif 60 <= days_in_advance <= 79:
        discount_percent = 20.0
    elif 45 <= days_in_advance <= 59:
        discount_percent = 10.0

    discount_amount = base_total * (discount_percent / 100)
    final_price = base_total - discount_amount
    
    booking_reference = 'WH-' + uuid.uuid4().hex[:8].upper()
    
    db = get_db()
    booking_id = None
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                INSERT INTO Bookings (booking_reference, user_id, city_id, check_in, check_out, num_guests, 
                                      base_price, discount_percent, total_price, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'confirmed')
            """, (booking_reference, session['user_id'], city_id, check_in_str, check_out_str, num_guests, 
                  base_total, discount_percent, final_price))
            booking_id = cursor.lastrowid
        db.commit()
        flash('Booking confirmed successfully!', 'success')
    except Exception as e:
        flash(f'Booking failed: {str(e)}', 'error')
    finally:
        db.close()

    return redirect(url_for('receipt', booking_id=booking_id))

@app.route('/receipt/<int:booking_id>')
@login_required
def receipt(booking_id):
    db = get_db()
    booking = None
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT b.*, c.city_name, u.username 
                FROM Bookings b
                JOIN Cities c ON b.city_id = c.city_id
                JOIN Users u ON b.user_id = u.user_id
                WHERE b.booking_id = %s AND b.user_id = %s
            """, (booking_id, session['user_id']))
            booking = cursor.fetchone()
    finally:
        db.close()
        
    if not booking:
        flash('Booking not found.', 'error')
        return redirect(url_for('index'))
        
    return render_template('receipt.html', booking=booking)

@app.route('/my-bookings')
@login_required
def my_bookings():
    """Show bookings for the logged-in user, with an optional status filter."""
    status_filter = request.args.get('filter', 'all')  # 'all', 'active', or 'cancelled'

    db = get_db()
    bookings = []
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT b.*, c.city_name
                FROM Bookings b
                JOIN Cities c ON b.city_id = c.city_id
                WHERE b.user_id = %s
                ORDER BY b.booking_date DESC
            """, (session['user_id'],))
            bookings = cursor.fetchall()
    finally:
        db.close()

    # Filter in Python so we never build SQL from user input
    if status_filter == 'active':
        bookings = [b for b in bookings if b['status'] == 'confirmed']
    elif status_filter == 'cancelled':
        bookings = [b for b in bookings if b['status'] == 'cancelled']

    return render_template('my_bookings.html', bookings=bookings, current_filter=status_filter)

@app.route('/cancel-booking/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM Bookings WHERE booking_id = %s AND user_id = %s", 
                           (booking_id, session['user_id']))
            booking = cursor.fetchone()
            
            if booking and booking['status'] == 'confirmed':
                check_in = booking['check_in']
                today = datetime.now().date()
                days_until_checkin = (check_in - today).days
                
                fee_percent = 0.0
                if days_until_checkin > 60:
                    fee_percent = 0.0
                elif 30 <= days_until_checkin <= 60:
                    fee_percent = 50.0
                else:
                    fee_percent = 100.0
                    
                fee_amount = float(booking['total_price']) * (fee_percent / 100)
                
                cursor.execute("""
                    UPDATE Bookings 
                    SET status = 'cancelled', cancellation_fee_percent = %s 
                    WHERE booking_id = %s
                """, (fee_percent, booking_id))
                db.commit()
                flash(f'Booking cancelled. Cancellation fee: £{fee_amount:.2f} ({fee_percent}%)', 'info')
            else:
                flash('Booking not found or already cancelled.', 'error')
    finally:
        db.close()
    return redirect(url_for('my_bookings'))
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404
if __name__ == '__main__':
    app.run(debug=True)