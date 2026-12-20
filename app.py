# Student Name: Ivan Tamrakar
# Module: UFCFES-30-1 Web Development and Databases

import os
import pymysql
from flask import Flask, render_template
from dotenv import load_dotenv

# Load database credentials from the local .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'local-development-key')

# Connection settings pulled from environment variables
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'wh_booking'),
    'cursorclass': pymysql.cursors.DictCursor
}


def get_db():
    """Open a new connection to the MySQL database."""
    return pymysql.connect(**DB_CONFIG)


@app.route('/')
def index():
    """Home page: loads all destinations dynamically from the database."""
    db = get_db()
    try:
        with db.cursor() as cursor:
            # Join cities with their seasonal rates and pivot peak/off-peak into columns
            cursor.execute("""
                SELECT c.city_id,
                       c.city_name,
                       c.total_capacity,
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
    """Static informational page about the booking system."""
    return render_template('about.html')


if __name__ == '__main__':
    app.run(debug=True)