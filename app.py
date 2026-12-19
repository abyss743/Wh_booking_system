# Student Name: Ivan Tamrakar
# Module: UFCFES-30-1 Web Development and Databases
import os
import pymysql
from flask import Flask, render_template, request, redirect, url_for, session, flash
from dotenv import load_dotenv
# Load environment variables from .env file
load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'super_secret_fallback_key')

# MySQL Configuration using Environment Variables
app.config['MYSQL_HOST'] = os.getenv('DB_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('DB_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('DB_PASSWORD', '')
app.config['MYSQL_DB'] = os.getenv('DB_NAME', 'wh_booking')

def get_db():
    """Connect to the MySQL database."""
    return pymysql.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
        database=app.config['MYSQL_DB'],
        cursorclass=pymysql.cursors.DictCursor # Returns rows as dictionaries
    )

# --- ROUTES ---

@app.route('/')
def index():
    """Home page route."""
    return render_template('index.html')

@app.route('/init-db')
def init_db_route():
    """Route to initialize the database with tables and seed data."""
    try:
        connection = get_db()
        with connection.cursor() as cursor:
            # Read the SQL file
            with open('database.sql', 'r') as file:
                sql_script = file.read()
            
            # Execute the entire script
            # We split by ';' to execute statements one by one safely in pymysql
            for statement in sql_script.split(';'):
                if statement.strip():
                    cursor.execute(statement)
        connection.commit()
        connection.close()
        return "Database initialized successfully with MySQL!"
    except Exception as e:
        return f"An error occurred: {str(e)}"

if __name__ == '__main__':
    app.run(debug=True)