import os
import sqlite3
import time
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import Flask, render_template, request, redirect, url_for, session, flash
import razorpay

app = Flask(__name__)
app.secret_key = 'parkease_secret_key_123' # Change this for security

# --- EMAIL CONFIG ---
# Use your Gmail address and an App Password (not your real Gmail password)
# To generate an App Password: Google Account -> Security -> App Passwords
EMAIL_SENDER = 'nimithasep@gmail.com'
EMAIL_PASSWORD = 'cpfwhjerikymomsx'
EMAIL_SMTP_SERVER = 'smtp.gmail.com'
EMAIL_SMTP_PORT = 587

# --- SMS CONFIG (Twilio) ---
# To send real SMS, get keys from twilio.com
TWILIO_ACCOUNT_SID = 'YOUR_TWILIO_SID'
TWILIO_AUTH_TOKEN  = 'YOUR_TWILIO_TOKEN'
TWILIO_PHONE_NUM   = 'YOUR_TWILIO_NUMBER'

def send_booking_sms(to_phone, user_name, booking_id, space_title, start_time, end_time, total_cost):
    """Send a booking confirmation SMS."""
    if not to_phone:
        print("[SMS] Skipping SMS: No phone number provided.")
        return

    message = (
        f"🅿️ ParkEase: Hi {user_name}! Booking #{booking_id} confirmed. "
        f"Location: {space_title}. Time: {start_time} - {end_time}. "
        f"Cost: Rs.{total_cost}. Thank you for using ParkEase!"
    )
    
    # Log to database so it shows up if there is a notification table
    log_notification(None, 'User SMS', message, to_phone)

    print(f"\n--- [SMS SIMULATION] ---")
    print(f"TO: {to_phone}")
    print(f"MESSAGE: {message}")
    print(f"------------------------\n")
    
    # To enable real SMS, uncomment below (requires 'pip install twilio')
    # try:
    #     from twilio.rest import Client
    #     client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    #     client.messages.create(body=message, from_=TWILIO_PHONE_NUM, to=to_phone)
    #     print(f"[SMS] Real SMS sent to {to_phone}")
    # except Exception as e:
    #     print(f"[SMS] Failed to send real SMS: {e}")

def log_notification(user_id, msg_type, content, recipient):
    try:
        db = get_db()
        db.execute("INSERT INTO notifications (user_id, type, content, recipient, timestamp) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
                   (user_id, msg_type, content, recipient))
        db.commit()
    except Exception as e:
        print(f"Logging error: {e}")

def send_owner_notification_email(owner_email, owner_name, customer_name, customer_contact, booking_id, space_title, start_time, end_time, amount):
    content = f"New Booking Alert: {space_title}. Customer: {customer_name}. Earnings: ₹{amount}."
    log_notification(None, 'Owner Email', content, owner_email)
    
    print("\n" + "="*50)
    print("🚀 [OWNER EMAIL SENT]")
    print(f"TO: {owner_email}")
    print(f"CONTENT: {content}")
    print("="*50 + "\n")

def send_owner_notification_sms(owner_phone, owner_name, customer_name, space_title, start_time, amount):
    content = f"New booking for {space_title} by {customer_name}. Earnings: ₹{amount}."
    log_notification(None, 'Owner SMS', content, owner_phone)

    print("\n" + "📱"*20)
    print(" [OWNER SMS SENT]")
    print(f"TO: {owner_phone}")
    print(f"MSG: {content}")
    print("📱"*20 + "\n")


def send_booking_email(to_email, user_name, booking_id, space_title, start_time, end_time, hours, vehicle_number, total_cost):
    """Send a booking confirmation email to the user."""
    if not to_email or '@' not in to_email:
        print(f"[Email] Skipping email: invalid or missing email address '{to_email}'")
        return
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'🅿️ ParkEase - Booking Confirmed! (Booking #{booking_id})'
        msg['From'] = EMAIL_SENDER
        msg['To'] = to_email

        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background:#f4f6fb; padding:30px;">
          <div style="max-width:600px;margin:auto;background:#fff;border-radius:16px;padding:36px;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
            <div style="text-align:center;margin-bottom:24px;">
              <span style="font-size:48px;">🅿️</span>
              <h1 style="color:#1a56db;margin:8px 0 0;">ParkEase</h1>
              <p style="color:#6b7280;margin:4px 0;">Your Parking Confirmation</p>
            </div>
            <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;padding:20px;margin-bottom:24px;text-align:center;">
              <p style="color:#16a34a;font-size:18px;font-weight:bold;margin:0;">✅ Booking Confirmed!</p>
            </div>
            <p style="color:#374151;font-size:16px;">Hi <strong>{user_name}</strong>,</p>
            <p style="color:#374151;">Your parking has been successfully booked. Here are your booking details:</p>
            <table style="width:100%;border-collapse:collapse;margin:20px 0;">
              <tr style="background:#f9fafb;">
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Booking ID</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#1a56db;font-weight:bold;">#{booking_id}</td>
              </tr>
              <tr>
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Parking Space</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{space_title}</td>
              </tr>
              <tr style="background:#f9fafb;">
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Vehicle Number</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{vehicle_number}</td>
              </tr>
              <tr>
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Start Time</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{start_time}</td>
              </tr>
              <tr style="background:#f9fafb;">
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">End Time</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{end_time}</td>
              </tr>
              <tr>
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Duration</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{hours} hour(s)</td>
              </tr>
              <tr style="background:#f0fdf4;">
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Total Paid</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#16a34a;font-weight:bold;font-size:18px;">₹{total_cost}</td>
              </tr>
            </table>
            <p style="color:#6b7280;font-size:14px;">Thank you for choosing ParkEase. Have a safe journey! 🚗</p>
            <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0;">
            <p style="color:#9ca3af;font-size:12px;text-align:center;">This is an automated email from ParkEase. Please do not reply.</p>
          </div>
        </body>
        </html>
        """

        msg.attach(MIMEText(html_body, 'html'))
        with smtplib.SMTP(EMAIL_SMTP_SERVER, EMAIL_SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, to_email, msg.as_string())
        print(f"[Email] Booking confirmation sent to {to_email}")
    except Exception as e:
        print(f"[Email] Failed to send email to {to_email}: {e}")

def send_welcome_email(to_email, user_name, username, role):
    """Send a welcome email to the user upon successful registration."""
    if not to_email or '@' not in to_email:
        print(f"[Email] Skipping welcome email: invalid or missing email address '{to_email}'")
        return
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = '🅿️ Welcome to ParkEase! Your Account is Ready'
        msg['From'] = EMAIL_SENDER
        msg['To'] = to_email

        role_label = 'Parking Owner' if role == 'owner' else 'User'
        role_icon = '🏢' if role == 'owner' else '🚗'

        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background:#f4f6fb; padding:30px;">
          <div style="max-width:600px;margin:auto;background:#fff;border-radius:16px;padding:36px;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
            <div style="text-align:center;margin-bottom:24px;">
              <span style="font-size:48px;">🅿️</span>
              <h1 style="color:#1a56db;margin:8px 0 0;">ParkEase</h1>
              <p style="color:#6b7280;margin:4px 0;">Smart Parking for Everyone</p>
            </div>
            <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:12px;padding:20px;margin-bottom:24px;text-align:center;">
              <p style="color:#1d4ed8;font-size:20px;font-weight:bold;margin:0;">🎉 Welcome aboard, {user_name}!</p>
            </div>
            <p style="color:#374151;font-size:16px;">Your ParkEase account has been created successfully. Here are your account details:</p>
            <table style="width:100%;border-collapse:collapse;margin:20px 0;">
              <tr style="background:#f9fafb;">
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Full Name</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{user_name}</td>
              </tr>
              <tr>
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Username</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#1a56db;font-weight:bold;">{username}</td>
              </tr>
              <tr style="background:#f9fafb;">
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Email</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{to_email}</td>
              </tr>
              <tr>
                <td style="padding:12px;border:1px solid #e5e7eb;font-weight:bold;color:#374151;">Account Type</td>
                <td style="padding:12px;border:1px solid #e5e7eb;color:#374151;">{role_icon} {role_label}</td>
              </tr>
            </table>
            <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;padding:16px;margin:20px 0;">
              <p style="color:#15803d;margin:0;font-size:14px;">✅ You can now <strong>login</strong> and start booking parking spaces near you!</p>
            </div>
            <p style="color:#6b7280;font-size:14px;">If you did not create this account, please ignore this email.</p>
            <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0;">
            <p style="color:#9ca3af;font-size:12px;text-align:center;">This is an automated email from ParkEase. Please do not reply.</p>
          </div>
        </body>
        </html>
        """

        msg.attach(MIMEText(html_body, 'html'))
        with smtplib.SMTP(EMAIL_SMTP_SERVER, EMAIL_SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, to_email, msg.as_string())
        print(f"[Email] Welcome email sent to {to_email}")
    except Exception as e:
        print(f"[Email] Failed to send welcome email to {to_email}: {e}")

# --- RAZORPAY CONFIG ---
# Get these from https://dashboard.razorpay.com/app/keys
RAZORPAY_KEY_ID = 'rzp_test_your_id'
RAZORPAY_KEY_SECRET = 'your_secret'
try:
    client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
except:
    client = None

DATABASE = 'parkngo.db'

def get_db():
    from flask import g
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE, timeout=20, check_same_thread=False)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    from flask import g
    if 'db' in g:
        g.db.close()

# --- IST Timezone Helper ---
from datetime import datetime, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))

def to_ist(utc_str):
    """Convert a UTC datetime string to IST formatted string."""
    if not utc_str:
        return ''
    try:
        # Try parsing with microseconds or without
        for fmt in ('%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S'):
            try:
                dt_utc = datetime.strptime(utc_str, fmt).replace(tzinfo=timezone.utc)
                dt_ist = dt_utc.astimezone(IST)
                return dt_ist.strftime('%d %b %Y, %I:%M %p IST')
            except ValueError:
                continue
        return utc_str  # return as-is if parsing fails
    except Exception:
        return utc_str

app.jinja_env.filters['ist_time'] = to_ist

def format_time(time_str):
    """Convert 'HH:MM' (24h) to 'HH:MM AM/PM'."""
    if not time_str:
        return 'N/A'
    try:
        t = datetime.strptime(time_str, '%H:%M')
        return t.strftime('%I:%M %p')
    except:
        return time_str

app.jinja_env.filters['format_time'] = format_time


def init_db():
    with get_db() as conn:
        # Create Users Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                name TEXT,
                contact TEXT
            )
        ''')

        # Check and add missing columns to users table
        cursor = conn.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in cursor.fetchall()]
        if 'role' not in columns:
            print("Fixing Database: Adding missing 'role' column...")
            conn.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
        if 'name' not in columns:
            print("Fixing Database: Adding missing 'name' column...")
            conn.execute("ALTER TABLE users ADD COLUMN name TEXT")
        if 'contact' not in columns:
            print("Fixing Database: Adding missing 'contact' column...")
            conn.execute("ALTER TABLE users ADD COLUMN contact TEXT")
        if 'email' not in columns:
            print("Fixing Database: Adding missing 'email' column...")
            conn.execute("ALTER TABLE users ADD COLUMN email TEXT")

        # Create Parking Spaces Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS parking_spaces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT,
                address TEXT,
                city TEXT,
                area TEXT,
                price_per_hour REAL,
                total_slots INTEGER,
                available_slots INTEGER,
                description TEXT,
                image TEXT,
                latitude TEXT,
                longitude TEXT,
                amenities TEXT,
                qr_code TEXT,
                upi_id TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')

        # Check and add missing columns to parking_spaces
        cursor = conn.execute("PRAGMA table_info(parking_spaces)")
        columns = [row[1] for row in cursor.fetchall()]
        if 'qr_code' not in columns:
            conn.execute("ALTER TABLE parking_spaces ADD COLUMN qr_code TEXT")
        if 'upi_id' not in columns:
            conn.execute("ALTER TABLE parking_spaces ADD COLUMN upi_id TEXT")

        # Create Bookings Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                space_id INTEGER,
                start_time TEXT,
                end_time TEXT,
                hours INTEGER,
                total_cost REAL,
                booking_date TEXT,
                status TEXT DEFAULT 'confirmed',
                vehicle_number TEXT,
                amount REAL,
                payment_status TEXT DEFAULT 'pending',
                payment_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (space_id) REFERENCES parking_spaces (id)
            )
        ''')

        # Check and add missing columns to bookings table
        b_cursor = conn.execute("PRAGMA table_info(bookings)")
        b_columns = [row[1] for row in b_cursor.fetchall()]
        bookings_migrations = [
            ('created_at',     "ALTER TABLE bookings ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
            ('payment_id',     "ALTER TABLE bookings ADD COLUMN payment_id TEXT"),
            ('payment_status', "ALTER TABLE bookings ADD COLUMN payment_status TEXT DEFAULT 'pending'"),
            ('amount',         "ALTER TABLE bookings ADD COLUMN amount REAL"),
            ('total_cost',     "ALTER TABLE bookings ADD COLUMN total_cost REAL"),
            ('hours',          "ALTER TABLE bookings ADD COLUMN hours INTEGER"),
            ('vehicle_number', "ALTER TABLE bookings ADD COLUMN vehicle_number TEXT"),
            ('vehicle_type',   "ALTER TABLE bookings ADD COLUMN vehicle_type TEXT"),
            ('proof_type',     "ALTER TABLE bookings ADD COLUMN proof_type TEXT"),
            ('proof_number',   "ALTER TABLE bookings ADD COLUMN proof_number TEXT"),
            ('start_time',     "ALTER TABLE bookings ADD COLUMN start_time TEXT"),
            ('end_time',       "ALTER TABLE bookings ADD COLUMN end_time TEXT"),
            ('booking_date',   "ALTER TABLE bookings ADD COLUMN booking_date TEXT"),
            ('status',         "ALTER TABLE bookings ADD COLUMN status TEXT DEFAULT 'confirmed'"),
        ]
        for col, sql in bookings_migrations:
            if col not in b_columns:
                print(f"Fixing Database: Adding missing '{col}' column to bookings...")
                conn.execute(sql)

        # Create Reviews Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                space_id INTEGER,
                rating INTEGER,
                comment TEXT,
                created_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(space_id) REFERENCES parking_spaces(id)
            )
        ''')

        # Create Favourites Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS favourites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                space_id INTEGER,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(space_id) REFERENCES parking_spaces(id)
            )
        ''')

        # Sample data
        # Check if data exists
        if not conn.execute("SELECT * FROM users LIMIT 1").fetchone():
            conn.execute("INSERT INTO users (username,password,role,name,contact) VALUES ('owner1','123','owner','Ramesh House','9876543210')")
            conn.execute("INSERT INTO users (username,password,role,name,contact) VALUES ('user1','123','user','Karthik','8765432109')")

            # Real-World Parking Locations for Trichy with GPay Integration
            spaces = [
                (1, "Ponni Delta Apartments", "North Kallanai Road, Thiruvanaikoil", "Trichy", "Srirangam", 35, 10, 10, "River-view apartment visitor slots.", "default_parking.jpg", "10.8580", "78.7150", "CCTV, 24x7 Security, Visitor Parking"),
                (1, "Jeyams Empire", "1/14, 1st Main Road, LIC Colony", "Trichy", "KK Nagar", 25, 5, 5, "Near Orchard School, LIC Colony.", "default_parking.jpg", "10.7930", "78.6920", "Security, EV Charging"),
                (1, "MKB Nest", "Plot No. 6, Anbazhagan Street, Sathanur", "Trichy", "KK Nagar", 20, 8, 8, "Quiet residential area.", "default_parking.jpg", "10.7850", "78.6950", "CCTV"),
                (1, "Tabs Complex", "Williams Road, Cantonment", "Trichy", "Cantonment", 45, 15, 15, "Prime commercial parking.", "default_parking.jpg", "10.8045", "78.6864", "Security, Valet, 24x7"),
                (1, "IndicoWorks Thillai Nagar", "Salai Road, Thillai Nagar", "Trichy", "Thillai Nagar", 40, 12, 12, "Co-working space parking.", "default_parking.jpg", "10.8257", "78.6833", "CCTV, Guard"),
                (1, "Vignesh Apsaraa", "Trunk Road, Thiruvanaikoil", "Trichy", "Srirangam", 30, 6, 6, "Safe residential spot.", "default_parking.jpg", "10.8520", "78.7050", "Security"),
                (1, "Hi Tech Apartments", "No.1 Tollgate Area", "Trichy", "TVS Tollgate", 25, 10, 10, "Near Tollgate.", "default_parking.jpg", "10.8167", "78.6833", "CCTV, Water"),
                (1, "Navarathna Park Residency", "K.K. Nagar Main Road", "Trichy", "KK Nagar", 30, 5, 5, "Luxury apartment parking.", "default_parking.jpg", "10.7950", "78.6980", "EV Charging, Security"),
                (1, "St. Pauls Complex", "Bharathidasan Salai, Cantonment", "Trichy", "Cantonment", 50, 20, 20, "Basement parking.", "default_parking.jpg", "10.8050", "78.6880", "Covered, Security"),
                (1, "Resident Parking", "No.12, 10th Cross, Thillai Nagar", "Trichy", "Thillai Nagar", 20, 2, 2, "Private house frontage.", "default_parking.jpg", "10.8280", "78.6850", "CCTV"),
            ]
            for s in spaces:
                conn.execute('''INSERT INTO parking_spaces 
                    (user_id,title,address,city,area,price_per_hour,total_slots,available_slots,description,image,latitude,longitude,amenities,upi_id,qr_code)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', s + ("", ""))

        conn.commit()

# Run the database fix on startup
with app.app_context():
    init_db()

# ---------------- ROUTES ----------------

@app.route('/')
def home():
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_bookings = db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    return render_template('home.html', total_users=total_users, total_bookings=total_bookings)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form.get('role', 'user')
        name = request.form.get('name', '')
        contact = request.form.get('contact', '')
        email = request.form.get('email', '')
        db = get_db()
        try:
            db.execute("INSERT INTO users (username, password, role, name, contact, email) VALUES (?, ?, ?, ?, ?, ?)", (username, password, role, name, contact, email))
            db.commit()
            # Send welcome email upon successful registration
            if email:
                try:
                    send_welcome_email(
                        to_email=email,
                        user_name=name or username,
                        username=username,
                        role=role
                    )
                except Exception as e:
                    print(f"[Email] Welcome email error: {e}")
            flash('Registration successful! A welcome email has been sent. Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists.', 'danger')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        print(f"Login attempt: username='{username}', password='{password}'")
        if user:
            print(f"User found: id={user['id']}, stored_password='{user['password']}', role='{user['role']}'")
            if user['password'] == password:
                session['user_id'] = user['id']
                session['name'] = user['name']
                session['role'] = user['role']
                flash(f'Welcome back, {user["name"]}!', 'success')
                
                # Role-based redirection
                if user['role'] == 'user':
                    return redirect(url_for('home'))
                else:
                    return redirect(url_for('dashboard'))
            else:
                print("Password mismatch")
        else:
            print("User not found")
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    db = get_db()
    
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    role = user['role']
    
    if role == 'owner':
        # Show owner's spaces and bookings
        spaces = db.execute("SELECT * FROM parking_spaces WHERE user_id = ?", (user_id,)).fetchall()
        
        # If owner has no spaces yet, redirect to add space page
        if not spaces:
            return redirect(url_for('add_space'))

        bookings = db.execute('''
            SELECT b.*, p.title FROM bookings b 
            JOIN parking_spaces p ON b.space_id = p.id 
            WHERE p.user_id = ? 
            ORDER BY b.id DESC
        ''', (user_id,)).fetchall()
        earnings_row = db.execute('''
            SELECT SUM(b.amount) as total 
            FROM bookings b 
            JOIN parking_spaces p ON b.space_id = p.id 
            WHERE p.user_id = ? AND b.payment_status = 'success'
        ''', (user_id,)).fetchone()
        earnings = earnings_row['total'] if earnings_row['total'] else 0
        return render_template('dashboard.html', role=role, spaces=spaces, bookings=bookings, earnings=earnings)
        
    elif role == 'provider':
        # System Administrator dashboard: show EVERYTHING
        bookings = db.execute('''
            SELECT b.*, p.title, p.area, p.city, u.name as customer_name, u.contact as customer_contact
            FROM bookings b
            JOIN parking_spaces p ON b.space_id = p.id
            JOIN users u ON b.user_id = u.id
            ORDER BY b.id DESC
        ''').fetchall()
        owners = db.execute("SELECT * FROM users WHERE role = 'owner'").fetchall()
        users = db.execute("SELECT * FROM users WHERE role = 'user'").fetchall()
        all_spaces = db.execute("SELECT * FROM parking_spaces").fetchall()
        
        return render_template('dashboard.html', 
                             role=role, 
                             bookings=bookings, 
                             owners=owners, 
                             users=users, 
                             all_spaces=all_spaces)
    else:
        # User dashboard: show their bookings
        bookings = db.execute('''
            SELECT b.*, p.title FROM bookings b 
            JOIN parking_spaces p ON b.space_id = p.id 
            WHERE b.user_id = ? 
            ORDER BY b.created_at DESC
        ''', (user_id,)).fetchall()
        return render_template('dashboard.html', role=role, bookings=bookings)

@app.route('/search', methods=['GET', 'POST'])
def search():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    import json
    db = get_db()
    
    # Default query: show everything with available slots
    query = "SELECT * FROM parking_spaces WHERE available_slots > 0"
    params = []

    if request.method == 'POST':
        city = request.form.get('city', '').strip()
        area = request.form.get('area', '').strip()
        if city:
            query += " AND city LIKE ? COLLATE NOCASE"
            params.append(f"%{city}%")
        if area:
            query += " AND area LIKE ? COLLATE NOCASE"
            params.append(f"%{area}%")
    
    spaces = db.execute(query, params).fetchall()

    # All spaces JSON for the default map view
    all_rows = db.execute("SELECT id, title, area, city, price_per_hour, latitude, longitude FROM parking_spaces WHERE available_slots > 0").fetchall()
    all_spaces_json = json.dumps([{
        'id': r['id'], 'title': r['title'], 'area': r['area'],
        'city': r['city'], 'price': r['price_per_hour'],
        'lat': float(r['latitude'] or 0), 'lng': float(r['longitude'] or 0)
    } for r in all_rows])

    return render_template('search.html', spaces=spaces, all_spaces_json=all_spaces_json)

@app.route('/api/nearby_slots')
def api_nearby_slots():
    city = request.args.get('city', '').strip()
    area = request.args.get('area', '').strip()
    
    db = get_db()
    query = "SELECT * FROM parking_spaces WHERE available_slots > 0"
    params = []
    
    if city:
        query += " AND city = ? COLLATE NOCASE"
        params.append(city)
    if area:
        query += " AND area = ? COLLATE NOCASE"
        params.append(area)
        
    query += " LIMIT 100"
    
    rows = db.execute(query, params).fetchall()
    return [{
        'id': r['id'],
        'title': r['title'],
        'address': r['address'],
        'price': r['price_per_hour'],
        'available': r['available_slots'],
        'lat': float(r['latitude'] or 0),
        'lng': float(r['longitude'] or 0)
    } for r in rows]

@app.route('/add_space', methods=['GET', 'POST'])
def add_space():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    db = get_db()
    user = db.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
    if user['role'] != 'owner':
        flash('Only owners can add parking spaces.', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        title = request.form['title']
        address = request.form['address']
        city = request.form['city']
        area = request.form['area']
        price = float(request.form['price'])
        slots = int(request.form['slots'])
        lat = request.form['lat']
        lng = request.form['lng']
        open_time = request.form.get('open_time', '06:00')
        close_time = request.form.get('close_time', '22:00')
        
        # Handle multiple amenities checkboxes
        amenities_list = request.form.getlist('amenities')
        amenities = ", ".join(amenities_list)

        # Handle image upload
        if not os.path.exists('static/uploads'): os.makedirs('static/uploads')
        
        image = request.files.get('image')
        image_filename = 'default_parking.jpg'
        if image and image.filename != '':
            image_filename = f"space_{int(time.time())}_{image.filename}"
            image.save(os.path.join('static/uploads', image_filename))

        # Handle QR Code upload
        qr_file = request.files.get('qr_code')
        qr_filename = ''
        if qr_file and qr_file.filename != '':
            qr_filename = f"qr_{int(time.time())}_{qr_file.filename}"
            qr_file.save(os.path.join('static/uploads', qr_filename))
        
        upi_id = request.form.get('upi_id', '')

        db = get_db()
        db.execute('''INSERT INTO parking_spaces 
            (user_id, title, address, city, area, price_per_hour, total_slots, available_slots, latitude, longitude, image, amenities, open_time, close_time, qr_code, upi_id) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
            (session['user_id'], title, address, city, area, price, slots, slots, lat, lng, image_filename, amenities, open_time, close_time, qr_filename, upi_id))
        db.commit()
        flash('Parking space listed successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('add_space.html')

@app.route('/space/<int:space_id>')
def space_details(space_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    space = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (space_id,)).fetchone()
    if not space:
        flash('Space not found.', 'danger')
        return redirect(url_for('search'))
    
    reviews = db.execute("SELECT r.*, u.name FROM reviews r JOIN users u ON r.user_id = u.id WHERE r.space_id = ?", (space_id,)).fetchall()
    return render_template('space_details.html', space=space, reviews=reviews)

@app.route('/book/<int:space_id>', methods=['GET', 'POST'])
def book(space_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    from datetime import datetime, timedelta
    user_id = session['user_id']
    db = get_db()
    space = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (space_id,)).fetchone()
    if not space or space['available_slots'] <= 0:
        flash('Space not available.', 'danger')
        return redirect(url_for('space_details', space_id=space_id))

    if request.method == 'POST':
        # Get the formatted time strings from the frontend
        start_display = request.form.get('start_time_display', '')
        end_display   = request.form.get('end_time_display', '')
        hours         = int(request.form.get('hours', 1))

        vehicle_number = request.form.get('vehicle_number', '').upper().strip()
        vehicle_type   = request.form.get('vehicle_type', '')
        proof_type     = request.form.get('proof_type', '')
        proof_number   = request.form.get('proof_number', '').strip()
        total_cost     = round(space['price_per_hour'] * hours, 2)

        cursor = db.execute('''INSERT INTO bookings
            (user_id, space_id, start_time, end_time, hours, total_cost,
             booking_date, vehicle_number, vehicle_type, proof_type, proof_number,
             amount, payment_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (user_id, space_id, start_display, end_display, hours, total_cost,
             datetime.now().date().isoformat(), vehicle_number, vehicle_type,
             proof_type, proof_number, total_cost, 'pending'))
        booking_id = cursor.lastrowid

        db.execute("UPDATE parking_spaces SET available_slots = available_slots - 1 WHERE id = ?", (space_id,))
        db.commit()

        flash('Booking created! Proceed to payment.', 'success')
        return redirect(url_for('payment', booking_id=booking_id))

    today = datetime.now(IST).date().isoformat()
    return render_template('book.html', space=space, today=today)

@app.route('/payment/<int:booking_id>', methods=['GET', 'POST'])
def payment(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking or booking['user_id'] != session['user_id']:
        flash('Invalid booking.', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        payment_method = request.form.get('payment_method', 'upi')
        transaction_id = request.form.get('transaction_id', '')
        
        # Use transaction_id if provided (for QR payments), otherwise generate a simulation ID
        final_payment_id = transaction_id if transaction_id else f"pay_{booking_id}_{payment_method}"
        
        db.execute("UPDATE bookings SET payment_status = 'success', payment_id = ? WHERE id = ?", (final_payment_id, booking_id))
        db.commit()

        # --- Send Booking Confirmation Email & SMS ---
        try:
            # Fetch fresh data to ensure accuracy
            user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
            refreshed_booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
            space = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (refreshed_booking['space_id'],)).fetchone() if refreshed_booking else None
            owner = db.execute("SELECT * FROM users WHERE id = ?", (space['user_id'],)).fetchone() if space else None
            
            if user and refreshed_booking and space:
                # Email to Customer
                if user['email']:
                    send_booking_email(
                        to_email=user['email'],
                        user_name=user['name'] or user['username'],
                        booking_id=booking_id,
                        space_title=space['title'],
                        start_time=refreshed_booking['start_time'],
                        end_time=refreshed_booking['end_time'],
                        hours=refreshed_booking['hours'],
                        vehicle_number=refreshed_booking['vehicle_number'],
                        total_cost=refreshed_booking['amount']
                    )
                
                # Email to Owner
                if owner and owner['email']:
                    send_owner_notification_email(
                        owner_email=owner['email'],
                        owner_name=owner['name'] or owner['username'],
                        customer_name=user['name'] or user['username'],
                        customer_contact=user['contact'],
                        booking_id=booking_id,
                        space_title=space['title'],
                        start_time=refreshed_booking['start_time'],
                        end_time=refreshed_booking['end_time'],
                        amount=refreshed_booking['amount']
                    )
                # SMS to Customer
                if user['contact']:
                    send_booking_sms(
                        to_phone=user['contact'],
                        user_name=user['name'] or user['username'],
                        booking_id=booking_id,
                        space_title=space['title'],
                        start_time=refreshed_booking['start_time'],
                        end_time=refreshed_booking['end_time'],
                        total_cost=refreshed_booking['amount']
                    )

                # SMS to Owner
                if owner and owner['contact']:
                    send_owner_notification_sms(
                        owner_phone=owner['contact'],
                        owner_name=owner['name'] or owner['username'],
                        customer_name=user['name'] or user['username'],
                        space_title=space['title'],
                        start_time=refreshed_booking['start_time'],
                        amount=refreshed_booking['amount']
                    )
        except Exception as e:
            print(f"[Alerts] Error during notifications: {e}")

        flash('Payment confirmed! Your spot is ready.', 'success')
        return redirect(url_for('booking_success', booking_id=booking_id))

    # Fetch space details (including qr_code and upi_id) for the payment page
    space = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (booking['space_id'],)).fetchone()
    return render_template('payment.html', booking=booking, space=space)

@app.route('/booking_success/<int:booking_id>')
def booking_success(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking or booking['user_id'] != session['user_id']:
        return redirect(url_for('dashboard'))
    
    space = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (booking['space_id'],)).fetchone()
    owner = db.execute("SELECT * FROM users WHERE id = ?", (space['user_id'],)).fetchone() if space else None
    customer = db.execute("SELECT * FROM users WHERE id = ?", (booking['user_id'],)).fetchone()
    
    return render_template('booking_success.html', booking=booking, space=space, owner=owner, customer=customer)
    
@app.route('/complete_booking/<int:booking_id>', methods=['POST'])
def complete_booking(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    # Get the space ID associated with this booking
    booking = db.execute("SELECT space_id, payment_status FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    
    if booking and booking['payment_status'] != 'completed':
        # Mark as completed and increment available_slots
        db.execute("UPDATE bookings SET payment_status = 'completed' WHERE id = ?", (booking_id,))
        db.execute("UPDATE parking_spaces SET available_slots = available_slots + 1 WHERE id = ?", (booking['space_id'],))
        db.commit()
        flash("Booking completed and slot released!", "success")
    
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('home'))

def auto_restock_slots():
    import sqlite3
    import time
    from datetime import datetime, timedelta, timezone
    IST = timezone(timedelta(hours=5, minutes=30))
    
    while True:
        try:
            time.sleep(30) # check every 30 seconds
            conn = sqlite3.connect('parkngo.db', timeout=20)
            conn.row_factory = sqlite3.Row
            bookings = conn.execute("SELECT id, space_id, end_time, payment_status FROM bookings WHERE payment_status IN ('success', 'pending')").fetchall()
            now_ist = datetime.now(IST).replace(tzinfo=None)
            
            for b in bookings:
                try:
                    end_dt = datetime.strptime(b['end_time'], "%Y-%m-%d, %I:%M %p")
                    if now_ist >= end_dt:
                        new_status = 'completed' if b['payment_status'] == 'success' else 'cancelled'
                        conn.execute("UPDATE bookings SET payment_status = ? WHERE id = ?", (new_status, b['id']))
                        conn.execute("UPDATE parking_spaces SET available_slots = available_slots + 1 WHERE id = ?", (b['space_id'],))
                        conn.commit()
                        print(f"[Auto-Restock] Booking {b['id']} marked {new_status}. Space {b['space_id']} slot restocked.")
                except Exception as e:
                    pass
            conn.close()
        except Exception as e:
            print(f"Auto-restock error: {e}")

if __name__ == '__main__':
    import webbrowser
    import threading
    import time

    def open_browser():
        time.sleep(2)  # Wait for server to start
        webbrowser.open('http://localhost:5000')

    threading.Thread(target=open_browser, daemon=True).start()
    threading.Thread(target=auto_restock_slots, daemon=True).start()
    app.run(debug=True, port=5000)