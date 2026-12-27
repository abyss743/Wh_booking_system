# World Hotels Booking System
**Student Name:** Ivan Tamrakar  
**Student ID:** [YOUR ID]  
**Module:** UFCFES-30-1 Web Development and Databases

## 📖 Project Overview
A full-stack web application for managing hotel bookings across 17 UK destinations. Built with Flask, MySQL, and a mobile-first responsive design.

## 🚀 Features
### End User
- **Dynamic Search:** Filter by date, room type, and currency.
- **Smart Pricing:** Automatic peak/off-peak detection and advanced booking discounts (up to 30%).
- **Secure Booking:** UUID-based references, CSRF protection, and hashed passwords.
- **Cancellation Logic:** Automated fee calculation based on days remaining.

### Admin Dashboard
- **CRUD Operations:** Manage destinations, users, and room status.
- **Live Analytics:** CSS-based revenue charts and occupancy tracking.
- **Role-Based Access:** Strict separation between standard users and admins.

## 🛠️ Tech Stack
- **Backend:** Python (Flask), PyMySQL
- **Database:** MySQL (3NF Normalized)
- **Frontend:** HTML5, CSS3 (Mobile-first), Vanilla JS
- **Security:** Werkzeug (Hashing), Flask-WTF (CSRF), python-dotenv

## ⚙️ How to Run
1. Clone the repository.
2. Create a virtual environment: `python -m venv venv`
3. Install dependencies: `pip install -r requirements.txt`
4. Configure `.env` with your MySQL credentials.
5. Run `python app.py` and visit `http://127.0.0.1:5000`.