# database.py
import mysql.connector
import hashlib
from datetime import datetime
from decimal import Decimal

# Global connection object (handle with care in multi-threaded apps, or pass it around)
# For simplicity here, we'll keep it global but often you'd manage connections per request/screen.
DB_CONNECTION = None

def get_db_connection():
    global DB_CONNECTION
    if DB_CONNECTION is None or not DB_CONNECTION.is_connected():
        try:
            db_config = {
                'host': 'localhost',
                'user': 'root',
                'password': 'root',
                'database': 'banking_app_db'
            }
            DB_CONNECTION = mysql.connector.connect(**db_config)
            print("Connected to MySQL database.")
        except mysql.connector.Error as err:
            print(f"Error connecting to MySQL: {err}")
            DB_CONNECTION = None # Ensure it's None if connection fails
            # In a real app, you'd raise an exception or show a user-friendly error.
    return DB_CONNECTION

def close_db_connection():
    global DB_CONNECTION
    if DB_CONNECTION and DB_CONNECTION.is_connected():
        DB_CONNECTION.close()
        DB_CONNECTION = None
        print("MySQL connection closed.")

def init_db():
    conn = get_db_connection()
    if not conn:
        return False # Indicate failure to connect

    cursor = conn.cursor()
    try:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                first_name VARCHAR(255),
                last_name VARCHAR(255),
                phone_number VARCHAR(20),
                bank_name VARCHAR(255),
                account_number VARCHAR(50),
                routing_number VARCHAR(50),
                account_type VARCHAR(50),
                bank_address TEXT,
                account_balance DECIMAL(15, 2) DEFAULT 0.00,
                is_active BOOLEAN DEFAULT TRUE,
                date_joined TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sender_id INT,
                receiver_id INT,
                amount DECIMAL(15, 2) NOT NULL,
                transaction_type VARCHAR(50) DEFAULT 'SEND',
                status VARCHAR(50) DEFAULT 'PENDING',
                description TEXT,
                transaction_fee DECIMAL(10, 2) DEFAULT 0.00,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (sender_id) REFERENCES users (id),
                FOREIGN KEY (receiver_id) REFERENCES users (id)
            )
        ''')
        conn.commit()
        print("MySQL database and tables initialized successfully!")
        return True
    except mysql.connector.Error as err:
        print(f"Error initializing database tables: {err}")
        return False
    finally:
        # Don't close conn here if you want to reuse the global connection.
        # Close cursor always.
        if cursor:
            cursor.close()

# Example CRUD functions
def register_user(email, password, first_name=None, last_name=None):
    conn = get_db_connection()
    if not conn: return False

    cursor = conn.cursor()
    try:
        # Hashing password (assuming password_hasher.py exists and is imported)
        password_hash = hashlib.sha256(password.encode()).hexdigest() # Simplistic, use a dedicated lib like bcrypt for production

        sql = '''INSERT INTO users (email, password_hash, first_name, last_name)
                 VALUES (%s, %s, %s, %s)'''
        cursor.execute(sql, (email, password_hash, first_name, last_name))
        conn.commit()
        print(f"User {email} registered successfully.")
        return True
    except mysql.connector.Error as err:
        print(f"Error registering user: {err}")
        conn.rollback() # Rollback on error
        return False
    finally:
        if cursor: cursor.close()

def authenticate_user(email, password):
    conn = get_db_connection()
    if not conn: return None # Return None on connection failure

    cursor = conn.cursor(dictionary=True) # dictionary=True makes rows accessible by column name
    try:
        sql = "SELECT id, password_hash, is_active FROM users WHERE email = %s"
        cursor.execute(sql, (email,))
        user_data = cursor.fetchone()

        if user_data:
            # Check password (assuming password_hasher.py would have a verify function)
            input_password_hash = hashlib.sha256(password.encode()).hexdigest()
            if user_data['password_hash'] == input_password_hash:
                if user_data['is_active']:
                    print(f"User {email} authenticated.")
                    return user_data['id']
                else:
                    print(f"User {email} is inactive.")
                    return None
            else:
                print(f"Incorrect password for {email}.")
                return None
        else:
            print(f"User {email} not found.")
            return None
    except mysql.connector.Error as err:
        print(f"Error authenticating user: {err}")
        return None
    finally:
        if cursor: cursor.close()

# Add more functions for transactions, updating balance, fetching user details, etc.