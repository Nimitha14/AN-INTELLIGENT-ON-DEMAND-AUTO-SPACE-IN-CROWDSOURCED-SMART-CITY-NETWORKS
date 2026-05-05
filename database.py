import sqlite3
import os

def get_db():
    db = sqlite3.connect('parkngo.db')
    db.row_factory = sqlite3.Row
    return db

def init_db():
    if os.path.exists('parkngo.db'):
        return  # already exists

    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT,
            contact TEXT
        );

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
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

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
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(space_id) REFERENCES parking_spaces(id)
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            space_id INTEGER,
            rating INTEGER,
            comment TEXT,
            created_at TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(space_id) REFERENCES parking_spaces(id)
        );

        CREATE TABLE IF NOT EXISTS favourites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            space_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(space_id) REFERENCES parking_spaces(id)
        );
    ''')

    # ===== SAMPLE DATA FOR PERFECT DEMO =====
    db.execute("INSERT INTO users (username,password,name,contact) VALUES ('owner1','123','Ramesh House','9876543210')")
    db.execute("INSERT INTO users (username,password,name,contact) VALUES ('user1','123','Karthik','8765432109')")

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
        db.execute('''INSERT INTO parking_spaces 
            (user_id,title,address,city,area,price_per_hour,total_slots,available_slots,description,image,latitude,longitude,amenities,upi_id,qr_code)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', s + ("nimithasep@okhdfcbank", "gpay_qr.png"))

    db.commit()
    print("✅ Database created with Trichy sample data + GPS coordinates")