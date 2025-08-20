import kivy
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Line
import mysql.connector
from mysql.connector import Error
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import re
import random
from kivy.core.window import Window

# ---
# Database Setup and Management
# ---

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',  # <<< IMPORTANT: Change this to your actual MySQL root password
    'database': 'banking_app1',
    'auth_plugin': 'mysql_native_password'
}

def get_db_connection():
    """
    Establishes and returns a connection to the MySQL database.
    Uses DB_CONFIG for connection parameters.
    Returns the connection object if successful, None otherwise.
    """
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        print("Database connected successfully.")
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def init_db():
    """
    Initializes the MySQL database by creating the 'banking_app' database
    if it doesn't exist, and then creating the 'users' and 'transactions' tables.
    """
    temp_conn = None
    conn = None
    try:
        # Connect without specifying a database to create the database itself
        temp_conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            auth_plugin=DB_CONFIG['auth_plugin']
        )
        temp_cursor = temp_conn.cursor()
        temp_cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        temp_conn.close()

        # Now connect to the newly created/existing database and create tables
        conn = get_db_connection()
        if not conn:
            print("Failed to get database connection after creation attempt.")
            return False

        cursor = conn.cursor()

        # Create users table with new `is_verified` column
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                first_name VARCHAR(100),
                last_name VARCHAR(100),
                phone_number VARCHAR(20),
                bank_name VARCHAR(100),
                account_number VARCHAR(50),
                routing_number VARCHAR(20),
                account_type VARCHAR(20),
                bank_address TEXT,
                account_balance DECIMAL(12,2) DEFAULT 0.00,
                is_active BOOLEAN DEFAULT TRUE,
                is_verified BOOLEAN DEFAULT FALSE,
                date_joined TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')

        # Create transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sender_id INT,
                receiver_id INT,
                amount DECIMAL(12,2) NOT NULL,
                transaction_type VARCHAR(20) DEFAULT 'SEND',
                status VARCHAR(20) DEFAULT 'PENDING',
                description TEXT,
                transaction_fee DECIMAL(10,2) DEFAULT 0.00,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                completed_at TIMESTAMP NULL,
                FOREIGN KEY (sender_id) REFERENCES users (id),
                FOREIGN KEY (receiver_id) REFERENCES users (id)
            )
        ''')

        conn.commit()
        print("MySQL database and tables initialized successfully!")
        return True
    except Error as e:
        print(f"Error during database initialization: {e}")
        return False
    finally:
        if temp_conn and temp_conn.is_connected():
            temp_conn.close()
        if conn and conn.is_connected():
            conn.close()


class User:
    """
    Represents a user in the banking application.
    Stores user attributes and provides utility methods.
    """
    def __init__(self, user_data_dict):
        """
        Initializes a User object from a dictionary of user data,
        typically fetched from the database with dictionary=True cursor.
        """
        self.id = user_data_dict.get('id')
        self.email = user_data_dict.get('email')
        self.password_hash = user_data_dict.get('password_hash')
        self.first_name = user_data_dict.get('first_name')
        self.last_name = user_data_dict.get('last_name')
        self.phone_number = user_data_dict.get('phone_number')
        self.bank_name = user_data_dict.get('bank_name')
        self.account_number = user_data_dict.get('account_number')
        self.routing_number = user_data_dict.get('routing_number')
        self.account_type = user_data_dict.get('account_type')
        self.bank_address = user_data_dict.get('bank_address')
        self.account_balance = user_data_dict.get('account_balance')
        self.is_active = user_data_dict.get('is_active')
        self.is_verified = user_data_dict.get('is_verified')
        self.date_joined = user_data_dict.get('date_joined')
        self.updated_at = user_data_dict.get('updated_at')

    def get_full_name(self):
        """Returns the user's full name, handling cases where names might be missing."""
        return f"{self.first_name or ''} {self.last_name or ''}".strip()

    def __repr__(self):
        return f"<User id={self.id}, email='{self.email}'>"


class DatabaseManager:
    """
    Manages all interactions with the banking application database.
    Provides static methods for user and transaction CRUD operations.
    """

    @staticmethod
    def hash_password(password):
        """Hashes a password using SHA256. For production, consider bcrypt."""
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def create_user(email, password, first_name, last_name, phone_number="",
                    bank_name="", account_number="", routing_number="",
                    account_type="", bank_address="", account_balance=0.00):
        """
        Creates a new user record in the database.
        Returns the user ID on success, None on failure.
        """
        conn = get_db_connection()
        if not conn:
            return False

        cursor = conn.cursor()
        try:
            password_hash = DatabaseManager.hash_password(password)
            sql = '''
                INSERT INTO users (email, password_hash, first_name, last_name,
                                  phone_number, bank_name, account_number,
                                  routing_number, account_type, bank_address, account_balance)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            '''
            cursor.execute(sql, (email, password_hash, first_name, last_name, phone_number,
                                 bank_name, account_number, routing_number, account_type,
                                 bank_address, Decimal(str(account_balance))))
            conn.commit()
            user_id = cursor.lastrowid
            print(f"User {email} created successfully.")
            return user_id
        except mysql.connector.IntegrityError as e:
            print(f"Error creating user: Email '{email}' already exists. {e}")
            return None
        except Error as e:
            print(f"Error creating user: {e}")
            conn.rollback()
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
            
    @staticmethod
    def verify_user_account(user_id):
        """Marks a user's account as verified."""
        conn = get_db_connection()
        if not conn:
            return False

        cursor = conn.cursor()
        try:
            cursor.execute('UPDATE users SET is_verified = TRUE WHERE id = %s', (user_id,))
            conn.commit()
            print(f"User {user_id} account verified.")
            return True
        except Error as e:
            print(f"Error verifying user account: {e}")
            conn.rollback()
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def authenticate_user(email, password):
        """
        Authenticates a user based on email and password.
        Returns a User object if authentication is successful, None otherwise.
        """
        conn = get_db_connection()
        if not conn:
            return None

        cursor = conn.cursor(dictionary=True)
        try:
            password_hash = DatabaseManager.hash_password(password)
            sql = 'SELECT * FROM users WHERE email = %s AND password_hash = %s AND is_active = TRUE'
            cursor.execute(sql, (email, password_hash))
            user_data = cursor.fetchone()

            if user_data:
                print(f"User {email} authenticated.")
                return User(user_data)
            print(f"Authentication failed for {email}.")
            return None
        except Error as e:
            print(f"Error authenticating user: {e}")
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def get_user_by_email(email):
        """
        Retrieves a user's details by their email address.
        Returns a User object if found, None otherwise.
        """
        conn = get_db_connection()
        if not conn:
            return None

        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
            user_data = cursor.fetchone()

            if user_data:
                return User(user_data)
            return None
        except Error as e:
            print(f"Error getting user by email: {e}")
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def update_user_balance(user_id, new_balance):
        """
        Updates the account balance for a specific user.
        Returns True on success, False on failure.
        """
        conn = get_db_connection()
        if not conn:
            return False

        cursor = conn.cursor()
        try:
            cursor.execute('UPDATE users SET account_balance = %s WHERE id = %s',
                           (Decimal(str(new_balance)), user_id))
            conn.commit()
            print(f"User {user_id} balance updated to {new_balance:.2f}.")
            return True
        except Error as e:
            print(f"Error updating user balance: {e}")
            conn.rollback()
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def create_transaction(sender_id, receiver_id, amount, description=""):
        """
        Records a new transaction in the database.
        Returns the transaction ID on success, None on failure.
        """
        conn = get_db_connection()
        if not conn:
            return None

        cursor = conn.cursor()
        try:
            sql = '''
                INSERT INTO transactions (sender_id, receiver_id, amount, description)
                VALUES (%s, %s, %s, %s)
            '''
            cursor.execute(sql, (sender_id, receiver_id, Decimal(str(amount)), description))
            transaction_id = cursor.lastrowid
            conn.commit()
            print(f"Transaction {transaction_id} created.")
            return transaction_id
        except Error as e:
            print(f"Error creating transaction: {e}")
            conn.rollback()
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def process_transaction(transaction_id):
        """
        Processes a pending transaction by updating sender/receiver balances
        and marking the transaction as COMPLETED or FAILED.
        Returns True if the transaction is successfully completed, False otherwise.
        """
        conn = get_db_connection()
        if not conn:
            return False

        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()

            cursor.execute('SELECT * FROM transactions WHERE id = %s FOR UPDATE', (transaction_id,))
            transaction = cursor.fetchone()

            if not transaction or transaction['status'] != 'PENDING':
                conn.rollback()
                print(f"Transaction {transaction_id} not found or already processed.")
                return False

            sender_id = transaction['sender_id']
            receiver_id = transaction['receiver_id']
            amount = transaction['amount']

            cursor.execute('SELECT id, account_balance FROM users WHERE id = %s FOR UPDATE', (sender_id,))
            sender_info = cursor.fetchone()
            if not sender_info:
                print(f"Sender {sender_id} not found.")
                conn.rollback()
                return False
            sender_balance = sender_info['account_balance']

            cursor.execute('SELECT id, account_balance FROM users WHERE id = %s FOR UPDATE', (receiver_id,))
            receiver_info = cursor.fetchone()
            if not receiver_info:
                print(f"Receiver {receiver_id} not found.")
                conn.rollback()
                return False
            receiver_balance = receiver_info['account_balance']

            if sender_balance >= amount:
                new_sender_balance = sender_balance - amount
                new_receiver_balance = receiver_balance + amount

                cursor.execute('UPDATE users SET account_balance = %s WHERE id = %s',
                               (new_sender_balance, sender_id))
                cursor.execute('UPDATE users SET account_balance = %s WHERE id = %s',
                               (new_receiver_balance, receiver_id))

                cursor.execute('''
                    UPDATE transactions
                    SET status = 'COMPLETED', completed_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                ''', (transaction_id,))

                conn.commit()
                print(f"Transaction {transaction_id} successfully completed.")
                return True
            else:
                cursor.execute('UPDATE transactions SET status = %s WHERE id = %s',
                               ('FAILED', transaction_id))
                conn.commit()
                print(f"Transaction {transaction_id} failed: Insufficient funds for sender {sender_id}.")
                return False
        except Error as e:
            print(f"Error processing transaction {transaction_id}: {e}")
            conn.rollback()
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def get_user_transactions(user_id):
        """
        Retrieves all transactions involving a specific user (sender or receiver).
        Returns a list of transaction dictionaries, ordered by creation date.
        """
        conn = get_db_connection()
        if not conn:
            return []

        cursor = conn.cursor(dictionary=True)
        try:
            sql = '''
                SELECT t.*,
                       s.email as sender_email, s.first_name as sender_first, s.last_name as sender_last,
                       r.email as receiver_email, r.first_name as receiver_first, r.last_name as receiver_last
                FROM transactions t
                JOIN users s ON t.sender_id = s.id
                JOIN users r ON t.receiver_id = r.id
                WHERE t.sender_id = %s OR t.receiver_id = %s
                ORDER BY t.created_at DESC
            '''
            cursor.execute(sql, (user_id, user_id))
            transactions = cursor.fetchall()
            return transactions
        except Error as e:
            print(f"Error getting user transactions: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()


# ---
# Kivy UI Screens
# ---

class LoginScreen(Screen):
    """
    Login screen for existing users.
    Handles user authentication and navigation to the dashboard.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))

        # Title
        title = Label(text='Mobile Banking App', font_size=dp(24), size_hint_y=None, height=dp(60))
        layout.add_widget(title)

        # Email input
        layout.add_widget(Label(text='Email:', size_hint_y=None, height=dp(30)))
        self.email_input = TextInput(multiline=False, size_hint_y=None, height=dp(40),
                                     input_type='mail', hint_text='Enter your email')
        layout.add_widget(self.email_input)

        # Password input
        layout.add_widget(Label(text='Password:', size_hint_y=None, height=dp(30)))
        self.password_input = TextInput(multiline=False, password=True, size_hint_y=None, height=dp(40),
                                        hint_text='Enter your password')
        layout.add_widget(self.password_input)

        # Login button
        login_btn = Button(text='Login', size_hint_y=None, height=dp(50),
                           background_normal='', background_color=(0.2, 0.6, 0.8, 1))
        login_btn.bind(on_press=self.login)
        layout.add_widget(login_btn)

        # Register button
        register_btn = Button(text='Register', size_hint_y=None, height=dp(50),
                              background_normal='', background_color=(0.1, 0.4, 0.6, 1))
        register_btn.bind(on_press=self.go_to_register)
        layout.add_widget(register_btn)

        self.add_widget(layout)

    def login(self, instance):
        """Attempts to log in the user with provided credentials."""
        email = self.email_input.text.strip()
        password = self.password_input.text.strip()

        if not email or not password:
            self.show_popup("Error", "Please enter both email and password.")
            return

        user = DatabaseManager.authenticate_user(email, password)
        if user:
            app = App.get_running_app()
            # Store the user temporarily and generate OTP
            app.current_user = user
            app.generate_otp(user.email, context='login')
            self.manager.current = 'otp_verification'
            self.clear_inputs()
        else:
            self.show_popup("Login Failed", "Invalid email or password.")

    def go_to_register(self, instance):
        """Navigates to the registration screen."""
        self.manager.current = 'register'
        self.clear_inputs()

    def clear_inputs(self):
        """Clears text from input fields."""
        self.email_input.text = ""
        self.password_input.text = ""

    def show_popup(self, title, message):
        """Displays a Kivy popup with a given title and message."""
        popup = Popup(title=title, content=Label(text=message, halign='center', valign='middle'),
                      size_hint=(0.8, 0.4), auto_dismiss=True)
        popup.open()


class RegisterScreen(Screen):
    """
    Registration screen for new users.
    Collects user details and creates a new account in the database.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        scroll = ScrollView()
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10), size_hint_y=None)
        layout.bind(minimum_height=layout.setter('height'))

        # Title
        title = Label(text='Register New Account', font_size=dp(20), size_hint_y=None, height=dp(50))
        layout.add_widget(title)

        # Input fields for registration
        self.email_input = self.create_input_field(layout, 'Email:', hint_text='Your email address')
        self.password_input = self.create_input_field(layout, 'Password:', password=True, hint_text='Create a password')
        self.first_name_input = self.create_input_field(layout, 'First Name:', hint_text='Your first name')
        self.last_name_input = self.create_input_field(layout, 'Last Name:', hint_text='Your last name')
        self.phone_input = self.create_input_field(layout, 'Phone Number:', hint_text='e.g., +1234567890')
        self.bank_name_input = self.create_input_field(layout, 'Bank Name:', hint_text='Your bank name (optional)')
        self.account_number_input = self.create_input_field(layout, 'Account Number:', hint_text='Your account number (optional)')
        self.routing_number_input = self.create_input_field(layout, 'Routing Number:', hint_text='Your routing number (optional)')
        self.balance_input = self.create_input_field(layout, 'Initial Balance:', hint_text='e.g., 100.00 (optional)', input_filter='float')

        # Register button
        register_btn = Button(text='Register', size_hint_y=None, height=dp(50),
                              background_normal='', background_color=(0.2, 0.6, 0.8, 1))
        register_btn.bind(on_press=self.register)
        layout.add_widget(register_btn)

        # Back button
        back_btn = Button(text='Back to Login', size_hint_y=None, height=dp(50),
                          background_normal='', background_color=(0.1, 0.4, 0.6, 1))
        back_btn.bind(on_press=self.go_to_login)
        layout.add_widget(back_btn)

        scroll.add_widget(layout)
        self.add_widget(scroll)

    def create_input_field(self, parent_layout, label_text, password=False, hint_text='', input_filter=None):
        """Helper to create a label and text input pair."""
        label = Label(text=label_text, size_hint_y=None, height=dp(30))
        parent_layout.add_widget(label)

        text_input = TextInput(multiline=False, password=password, size_hint_y=None, height=dp(40),
                               hint_text=hint_text, input_filter=input_filter)
        parent_layout.add_widget(text_input)
        return text_input

    def register(self, instance):
        """Attempts to register a new user with provided details."""
        email = self.email_input.text.strip()
        password = self.password_input.text.strip()
        first_name = self.first_name_input.text.strip()
        last_name = self.last_name_input.text.strip()

        # Basic required field validation
        if not all([email, password, first_name, last_name]):
            self.show_popup("Error", "Please fill in all required fields (Email, Password, First Name, Last Name).")
            return

        # Validate email format
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            self.show_popup("Error", "Please enter a valid email address.")
            return
            
        # Basic password strength check
        if len(password) < 6:
            self.show_popup("Error", "Password must be at least 6 characters long.")
            return

        # Get optional fields
        phone_number = self.phone_input.text.strip()
        bank_name = self.bank_name_input.text.strip()
        account_number = self.account_number_input.text.strip()
        routing_number = self.routing_number_input.text.strip()
        
        try:
            balance = Decimal(self.balance_input.text.strip()) if self.balance_input.text.strip() else Decimal('0.00')
            if balance < 0:
                 self.show_popup("Error", "Initial balance cannot be negative.")
                 return
        except (InvalidOperation, ValueError):
            self.show_popup("Error", "Please enter a valid number for initial balance.")
            return

        user_id = DatabaseManager.create_user(
            email, password, first_name, last_name, phone_number,
            bank_name, account_number, routing_number, "Checking", "N/A", balance
        )

        if user_id:
            app = App.get_running_app()
            # Store the newly created user for OTP verification
            app.current_user = DatabaseManager.get_user_by_email(email)
            app.generate_otp(email, context='signup')
            self.show_popup("Success", "Account created successfully! Please verify your email with the OTP.")
            self.manager.current = 'otp_verification'
            self.clear_inputs()
        else:
            self.show_popup("Registration Failed", "This email is already registered. Please use a different email.")

    def go_to_login(self, instance):
        """Navigates back to the login screen."""
        self.manager.current = 'login'
        self.clear_inputs()

    def clear_inputs(self):
        """Clears all text inputs on the registration screen."""
        self.email_input.text = ""
        self.password_input.text = ""
        self.first_name_input.text = ""
        self.last_name_input.text = ""
        self.phone_input.text = ""
        self.bank_name_input.text = ""
        self.account_number_input.text = ""
        self.routing_number_input.text = ""
        self.balance_input.text = ""

    def show_popup(self, title, message):
        """Displays a Kivy popup."""
        popup = Popup(title=title, content=Label(text=message, halign='center', valign='middle'),
                      size_hint=(0.8, 0.4), auto_dismiss=True)
        popup.open()


class DashboardScreen(Screen):
    """
    Dashboard screen displaying user's balance and recent transactions.
    Provides navigation to send money and transaction history.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))

        # Welcome message
        self.welcome_label = Label(text='Welcome!', font_size=dp(18), size_hint_y=None, height=dp(50),
                                   color=(0.2, 0.6, 0.8, 1))
        layout.add_widget(self.welcome_label)

        # Balance display
        self.balance_label = Label(text='Balance: $0.00', font_size=dp(24), bold=True, size_hint_y=None, height=dp(60),
                                   color=(0.1, 0.8, 0.1, 1))
        layout.add_widget(self.balance_label)

        # Action Buttons
        button_layout = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(60))
        send_money_btn = Button(text='Send Money', background_normal='', background_color=(0.2, 0.7, 0.9, 1))
        send_money_btn.bind(on_press=self.go_to_send_money)
        button_layout.add_widget(send_money_btn)

        history_btn = Button(text='Transaction History', background_normal='', background_color=(0.1, 0.5, 0.7, 1))
        history_btn.bind(on_press=self.go_to_history)
        button_layout.add_widget(history_btn)
        layout.add_widget(button_layout)
        
        # Recent transactions section
        transactions_header = Label(text='Recent Transactions', font_size=dp(16), size_hint_y=None, height=dp(40),
                                   color=(0.8, 0.8, 0.8, 1), bold=True)
        layout.add_widget(transactions_header)

        # Create a container for the transaction list
        self.transactions_container = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(2))
        self.transactions_container.bind(minimum_height=self.transactions_container.setter('height'))

        # Add background to the transactions container
        with self.transactions_container.canvas.before:
            Color(0.15, 0.15, 0.15, 1)  # Dark background
            self.trans_bg_rect = Rectangle(size=self.transactions_container.size, pos=self.transactions_container.pos)
        self.transactions_container.bind(size=self._update_trans_bg, pos=self._update_trans_bg)

        scroll = ScrollView(size_hint=(1, 0.4))  # Fixed height for recent transactions
        scroll.add_widget(self.transactions_container)
        layout.add_widget(scroll)

        # Logout button
        logout_btn = Button(text='Logout', size_hint_y=None, height=dp(50),
                            background_normal='', background_color=(0.8, 0.2, 0.2, 1))
        logout_btn.bind(on_press=self.logout)
        layout.add_widget(logout_btn)

        self.add_widget(layout)

    def _update_trans_bg(self, instance, value):
        """Update the background rectangle for transactions container."""
        self.trans_bg_rect.size = instance.size
        self.trans_bg_rect.pos = instance.pos

    def on_enter(self):
        """Called when the screen becomes active. Updates dashboard data."""
        self.update_dashboard()

    def update_dashboard(self):
        """Fetches and displays updated user balance and recent transactions."""
        app = App.get_running_app()
        if hasattr(app, 'current_user') and app.current_user:
            # Refresh user data from DB to get latest balance
            updated_user = DatabaseManager.get_user_by_email(app.current_user.email)
            if updated_user:
                app.current_user = updated_user
                user = updated_user

                self.welcome_label.text = f'Welcome, {user.get_full_name()}!'
                self.balance_label.text = f'Balance: ${user.account_balance:.2f}'

                # Load recent transactions
                self.load_recent_transactions(user.id)
            else:
                self.show_popup("Error", "Failed to load user data. Please relogin.")
                self.manager.current = 'login'
        else:
            self.manager.current = 'login'

    def load_recent_transactions(self, user_id):
        """Loads and displays the most recent transactions in a list format."""
        self.transactions_container.clear_widgets()

        transactions = DatabaseManager.get_user_transactions(user_id)[:5]  # Get last 5 transactions
        if not transactions:
            no_trans_label = Label(text="No recent transactions.", 
                                 size_hint_y=None, height=dp(50), 
                                 color=(0.7, 0.7, 0.7, 1))
            self.transactions_container.add_widget(no_trans_label)
            return

        for i, transaction in enumerate(transactions):
            transaction_item = self.create_transaction_list_item(transaction, user_id, i == 0)
            self.transactions_container.add_widget(transaction_item)

    def create_transaction_list_item(self, transaction, current_user_id, is_first=False):
        """Creates a clean list item for a transaction."""
        item_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60), padding=dp(10), spacing=dp(10))
        
        # Add background and border for each list item
        with item_layout.canvas.before:
            Color(0.2, 0.2, 0.2, 1)  # Slightly lighter background for items
            self.item_rect = Rectangle(size=item_layout.size, pos=item_layout.pos)
        
        # Add border line
        with item_layout.canvas.after:
            Color(0.3, 0.3, 0.3, 1)  # Border color
            self.border_line = Line(points=[item_layout.x, item_layout.y, item_layout.x + item_layout.width, item_layout.y], width=1)
        
        item_layout.bind(size=self._update_item_graphics, pos=self._update_item_graphics)

        # Determine transaction type and details
        is_sender = (transaction['sender_id'] == current_user_id)
        
        if is_sender:
            contact_name = f"{transaction['receiver_first']} {transaction['receiver_last']}"
            transaction_type = "Sent to"
            amount_text = f"-${transaction['amount']:.2f}"
            amount_color = (0.9, 0.3, 0.3, 1)  # Red for outgoing
        else:
            contact_name = f"{transaction['sender_first']} {transaction['sender_last']}"
            transaction_type = "Received from"
            amount_text = f"+${transaction['amount']:.2f}"
            amount_color = (0.3, 0.8, 0.3, 1)  # Green for incoming

        # Left section - Transaction details
        left_section = BoxLayout(orientation='vertical', size_hint_x=0.7, spacing=dp(2))
        
        # Contact name and type
        contact_label = Label(text=f"{transaction_type} {contact_name}", 
                            size_hint_y=None, height=dp(25), 
                            halign='left', valign='middle', 
                            color=(1, 1, 1, 1), font_size=dp(14), bold=True)
        contact_label.bind(size=contact_label.setter('text_size'))
        left_section.add_widget(contact_label)
        
        # Status and date
        date_str = transaction['created_at'].strftime('%m/%d %H:%M')
        status_text = f"{transaction['status']} • {date_str}"
        status_label = Label(text=status_text, 
                           size_hint_y=None, height=dp(20), 
                           halign='left', valign='middle', 
                           color=(0.7, 0.7, 0.7, 1), font_size=dp(12))
        status_label.bind(size=status_label.setter('text_size'))
        left_section.add_widget(status_label)

        # Right section - Amount
        right_section = BoxLayout(orientation='vertical', size_hint_x=0.3)
        amount_label = Label(text=amount_text, 
                           size_hint_y=None, height=dp(45), 
                           halign='right', valign='middle', 
                           color=amount_color, font_size=dp(16), bold=True)
        amount_label.bind(size=amount_label.setter('text_size'))
        right_section.add_widget(amount_label)

        item_layout.add_widget(left_section)
        item_layout.add_widget(right_section)
        
        return item_layout

    def _update_item_graphics(self, instance, value):
        """Update the graphics for list items."""
        if hasattr(instance, 'canvas'):
            # Update rectangle
            for instruction in instance.canvas.before.children:
                if isinstance(instruction, Rectangle):
                    instruction.size = instance.size
                    instruction.pos = instance.pos
            
            # Update border line
            for instruction in instance.canvas.after.children:
                if isinstance(instruction, Line):
                    instruction.points = [instance.x, instance.y, instance.x + instance.width, instance.y]

    def go_to_send_money(self, instance):
        """Navigates to the send money screen."""
        self.manager.current = 'send_money'

    def go_to_history(self, instance):
        """Navigates to the transaction history screen."""
        self.manager.current = 'history'

    def logout(self, instance):
        """Logs out the current user and navigates to the login screen."""
        app = App.get_running_app()
        app.current_user = None
        self.manager.current = 'login'
        self.show_popup("Logged Out", "You have been successfully logged out.")
    
    def show_popup(self, title, message):
        """Displays a Kivy popup."""
        popup = Popup(title=title, content=Label(text=message, halign='center', valign='middle'),
                      size_hint=(0.8, 0.4), auto_dismiss=True)
        popup.open()


class SendMoneyScreen(Screen):
    """
    Screen for sending money to another user via their email.
    Handles validation and initiates the transaction process.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))

        # Title
        title = Label(text='Send Money', font_size=dp(20), size_hint_y=None, height=dp(50))
        layout.add_widget(title)

        # Receiver email
        self.receiver_input = self.create_input_field(layout, 'Receiver Email:', hint_text='Recipient\'s email')
        
        # Amount
        self.amount_input = self.create_input_field(layout, 'Amount:', hint_text='Amount to send (e.g., 50.00)', input_filter='float')
        
        # Description
        layout.add_widget(Label(text='Description (optional):', size_hint_y=None, height=dp(30)))
        self.description_input = TextInput(multiline=True, size_hint_y=None, height=dp(80), hint_text='Add a note for the transaction')
        layout.add_widget(self.description_input)

        # Send button
        send_btn = Button(text='Send Money', size_hint_y=None, height=dp(50),
                          background_normal='', background_color=(0.1, 0.7, 0.2, 1))
        send_btn.bind(on_press=self.send_money)
        layout.add_widget(send_btn)

        # Back button
        back_btn = Button(text='Back to Dashboard', size_hint_y=None, height=dp(50),
                          background_normal='', background_color=(0.4, 0.4, 0.4, 1))
        back_btn.bind(on_press=self.go_to_dashboard)
        layout.add_widget(back_btn)

        self.add_widget(layout)

    def create_input_field(self, parent_layout, label_text, password=False, hint_text='', input_filter=None):
        """Helper to create a label and text input pair."""
        label = Label(text=label_text, size_hint_y=None, height=dp(30))
        parent_layout.add_widget(label)

        text_input = TextInput(multiline=False, password=password, size_hint_y=None, height=dp(40),
                               hint_text=hint_text, input_filter=input_filter)
        parent_layout.add_widget(text_input)
        return text_input

    def send_money(self, instance):
        """Executes the money transfer transaction."""
        app = App.get_running_app()
        if not hasattr(app, 'current_user') or not app.current_user:
            self.show_popup("Error", "Please log in first.")
            return

        receiver_email = self.receiver_input.text.strip()
        amount_text = self.amount_input.text.strip()
        description = self.description_input.text.strip()

        # Validate inputs
        if not receiver_email or not amount_text:
            self.show_popup("Error", "Please enter receiver email and amount.")
            return
        
        try:
            amount = Decimal(amount_text)
            if amount <= 0:
                self.show_popup("Error", "Amount must be greater than 0.")
                return
        except (InvalidOperation, ValueError):
            self.show_popup("Error", "Please enter a valid numeric amount.")
            return

        # Check if receiver exists
        receiver = DatabaseManager.get_user_by_email(receiver_email)
        if not receiver:
            self.show_popup("Error", "User with this email does not exist.")
            return

        # Check if sending to self
        if receiver.id == app.current_user.id:
            self.show_popup("Error", "You cannot send money to yourself.")
            return

        # Refresh sender's balance before checking
        sender_user = DatabaseManager.get_user_by_email(app.current_user.email)
        if not sender_user:
            self.show_popup("Error", "Could not refresh sender balance. Please try again.")
            return

        if amount > sender_user.account_balance:
            self.show_popup("Error", f"Insufficient balance. Your current balance is ${sender_user.account_balance:.2f}.")
            return
            
        # Store transaction details temporarily and request OTP
        app.pending_transaction = {
            'sender_id': sender_user.id,
            'receiver_id': receiver.id,
            'amount': amount,
            'description': description
        }
        app.generate_otp(sender_user.email, context='transaction')
        self.show_popup("Verify Transaction", f"An OTP has been sent to your email to confirm the transaction.")
        self.manager.current = 'otp_verification'

    def go_to_dashboard(self, instance):
        """Navigates back to the dashboard screen."""
        self.manager.current = 'dashboard'
        self.clear_inputs()

    def clear_inputs(self):
        """Clears text from input fields."""
        self.receiver_input.text = ""
        self.amount_input.text = ""
        self.description_input.text = ""

    def show_popup(self, title, message):
        """Displays a Kivy popup."""
        popup = Popup(title=title, content=Label(text=message, halign='center', valign='middle'),
                      size_hint=(0.8, 0.4), auto_dismiss=True)
        popup.open()


class HistoryScreen(Screen):
    """
    Screen to display a comprehensive list of all transactions
    (sent and received) for the logged-in user.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))

        # Title
        title = Label(text='Transaction History', font_size=dp(20), size_hint_y=None, height=dp(50), bold=True)
        layout.add_widget(title)

        # Create the main transactions list container
        self.transactions_list = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(1))
        self.transactions_list.bind(minimum_height=self.transactions_list.setter('height'))

        # Add background to the list
        with self.transactions_list.canvas.before:
            Color(0.15, 0.15, 0.15, 1)  # Dark background for the list
            self.list_bg_rect = Rectangle(size=self.transactions_list.size, pos=self.transactions_list.pos)
        self.transactions_list.bind(size=self._update_list_bg, pos=self._update_list_bg)

        scroll = ScrollView()
        scroll.add_widget(self.transactions_list)
        layout.add_widget(scroll)

        # Back button
        back_btn = Button(text='Back to Dashboard', size_hint_y=None, height=dp(50),
                          background_normal='', background_color=(0.4, 0.4, 0.4, 1))
        back_btn.bind(on_press=self.go_to_dashboard)
        layout.add_widget(back_btn)

        self.add_widget(layout)

    def _update_list_bg(self, instance, value):
        """Update the background rectangle for the transactions list."""
        self.list_bg_rect.size = instance.size
        self.list_bg_rect.pos = instance.pos

    def on_enter(self):
        """Called when the screen becomes active. Loads transactions."""
        self.load_transactions()

    def load_transactions(self):
        """Fetches and displays all transactions for the current user in list format."""
        app = App.get_running_app()
        if not hasattr(app, 'current_user') or not app.current_user:
            self.transactions_list.clear_widgets()
            no_user_label = Label(text="Please log in to view history.", 
                                size_hint_y=None, height=dp(50),
                                color=(0.7, 0.7, 0.7, 1))
            self.transactions_list.add_widget(no_user_label)
            return

        self.transactions_list.clear_widgets()

        transactions = DatabaseManager.get_user_transactions(app.current_user.id)
        
        if not transactions:
            no_trans_label = Label(text="No transactions yet.", 
                                 size_hint_y=None, height=dp(50),
                                 color=(0.7, 0.7, 0.7, 1))
            self.transactions_list.add_widget(no_trans_label)
            return

        for i, transaction in enumerate(transactions):
            transaction_item = self.create_history_list_item(transaction, app.current_user.id, i == 0)
            self.transactions_list.add_widget(transaction_item)

    def create_history_list_item(self, transaction, current_user_id, is_first=False):
        """Creates a detailed list item for transaction history."""
        item_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(80), padding=dp(15), spacing=dp(5))
        
        # Add background and border for each list item
        with item_layout.canvas.before:
            Color(0.22, 0.22, 0.22, 1)  # Slightly lighter background for items
            self.hist_item_rect = Rectangle(size=item_layout.size, pos=item_layout.pos)
        
        # Add border line at bottom
        with item_layout.canvas.after:
            Color(0.35, 0.35, 0.35, 1)  # Border color
            self.hist_border_line = Line(points=[item_layout.x, item_layout.y, item_layout.x + item_layout.width, item_layout.y], width=1)
        
        item_layout.bind(size=self._update_hist_item_graphics, pos=self._update_hist_item_graphics)

        # Top row - Main transaction info
        top_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(35))
        
        # Determine transaction details
        is_sender = (transaction['sender_id'] == current_user_id)
        
        if is_sender:
            contact_name = f"{transaction['receiver_first']} {transaction['receiver_last']}"
            transaction_type = "Sent to"
            amount_text = f"-${transaction['amount']:.2f}"
            amount_color = (0.9, 0.3, 0.3, 1)  # Red for outgoing
        else:
            contact_name = f"{transaction['sender_first']} {transaction['sender_last']}"
            transaction_type = "Received from"
            amount_text = f"+${transaction['amount']:.2f}"
            amount_color = (0.3, 0.8, 0.3, 1)  # Green for incoming

        # Left side - Contact and type
        left_info = Label(text=f"{transaction_type} {contact_name}", 
                         size_hint_x=0.65, 
                         halign='left', valign='middle', 
                         color=(1, 1, 1, 1), font_size=dp(15), bold=True)
        left_info.bind(size=left_info.setter('text_size'))
        top_row.add_widget(left_info)
        
        # Right side - Amount
        amount_label = Label(text=amount_text, 
                           size_hint_x=0.35,
                           halign='right', valign='middle', 
                           color=amount_color, font_size=dp(16), bold=True)
        amount_label.bind(size=amount_label.setter('text_size'))
        top_row.add_widget(amount_label)

        # Bottom row - Status, date, and description
        bottom_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(25))
        
        # Status and date
        date_str = transaction['created_at'].strftime('%Y-%m-%d %H:%M')
        status_info = f"{transaction['status']} • {date_str}"
        
        if transaction['description']:
            status_info += f" • {transaction['description'][:30]}{'...' if len(transaction['description']) > 30 else ''}"
        
        status_label = Label(text=status_info, 
                           halign='left', valign='middle', 
                           color=(0.7, 0.7, 0.7, 1), font_size=dp(12))
        status_label.bind(size=status_label.setter('text_size'))
        bottom_row.add_widget(status_label)

        item_layout.add_widget(top_row)
        item_layout.add_widget(bottom_row)
        
        return item_layout

    def _update_hist_item_graphics(self, instance, value):
        """Update the graphics for history list items."""
        if hasattr(instance, 'canvas'):
            # Update rectangle
            for instruction in instance.canvas.before.children:
                if isinstance(instruction, Rectangle):
                    instruction.size = instance.size
                    instruction.pos = instance.pos
            
            # Update border line
            for instruction in instance.canvas.after.children:
                if isinstance(instruction, Line):
                    instruction.points = [instance.x, instance.y, instance.x + instance.width, instance.y]

    def go_to_dashboard(self, instance):
        """Navigates back to the dashboard screen."""
        self.manager.current = 'dashboard'

class OTPVerificationScreen(Screen):
    """
    New screen to handle OTP verification for various actions.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.context = ''
        self.user_email = ''
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))

        self.title_label = Label(text='Verify with OTP', font_size=dp(24), size_hint_y=None, height=dp(60))
        layout.add_widget(self.title_label)

        self.message_label = Label(text='An OTP has been sent to your email.', font_size=dp(16), size_hint_y=None, height=dp(50))
        layout.add_widget(self.message_label)
        
        layout.add_widget(Label(text='Enter OTP:', size_hint_y=None, height=dp(30)))
        self.otp_input = TextInput(multiline=False, size_hint_y=None, height=dp(40),
                                   input_filter='int', hint_text='e.g., 123456',
                                   halign='center', font_size=dp(20))
        layout.add_widget(self.otp_input)

        verify_btn = Button(text='Verify', size_hint_y=None, height=dp(50),
                            background_normal='', background_color=(0.2, 0.7, 0.9, 1))
        verify_btn.bind(on_press=self.verify_otp)
        layout.add_widget(verify_btn)

        resend_btn = Button(text='Resend OTP', size_hint_y=None, height=dp(50),
                            background_normal='', background_color=(0.1, 0.4, 0.6, 1))
        resend_btn.bind(on_press=self.resend_otp)
        layout.add_widget(resend_btn)
        
        back_btn = Button(text='Cancel', size_hint_y=None, height=dp(50),
                          background_normal='', background_color=(0.4, 0.4, 0.4, 1))
        back_btn.bind(on_press=self.cancel)
        layout.add_widget(back_btn)

        self.add_widget(layout)

    def on_enter(self, *args):
        """Called when this screen becomes the current screen."""
        app = App.get_running_app()
        self.context = app.otp_context
        self.user_email = app.current_user.email
        
        if self.context == 'login':
            self.title_label.text = 'Login Verification'
            self.message_label.text = f'An OTP has been sent to {self.user_email}.'
        elif self.context == 'signup':
            self.title_label.text = 'Account Verification'
            self.message_label.text = f'An OTP has been sent to {self.user_email} to verify your account.'
        elif self.context == 'transaction':
            self.title_label.text = 'Transaction Verification'
            self.message_label.text = f'An OTP has been sent to {self.user_email} to authorize the transfer.'

    def verify_otp(self, instance):
        """Checks the entered OTP against the stored one."""
        app = App.get_running_app()
        otp_entered = self.otp_input.text.strip()
        
        if not otp_entered:
            self.show_popup("Error", "Please enter the OTP.")
            return

        if app.verify_otp(self.user_email, otp_entered):
            self.handle_success()
        else:
            self.show_popup("Verification Failed", "Invalid or expired OTP.")
    
    def handle_success(self):
        """Performs the final action based on the context."""
        app = App.get_running_app()
        
        if self.context == 'login':
            self.show_popup("Success", "Login successful!")
            self.manager.current = 'dashboard'
        elif self.context == 'signup':
            DatabaseManager.verify_user_account(app.current_user.id)
            self.show_popup("Success", "Account verified! You can now log in.")
            app.current_user = None # Clear current_user as they now need to login
            self.manager.current = 'login'
        elif self.context == 'transaction':
            # Process the pending transaction
            pending_trans = app.pending_transaction
            if pending_trans:
                transaction_id = DatabaseManager.create_transaction(
                    pending_trans['sender_id'],
                    pending_trans['receiver_id'],
                    pending_trans['amount'],
                    pending_trans['description']
                )
                if transaction_id and DatabaseManager.process_transaction(transaction_id):
                    self.show_popup("Success", f"Transaction completed successfully!")
                else:
                    self.show_popup("Failed", "Transaction could not be completed.")
            app.pending_transaction = None # Clear pending transaction data
            self.manager.current = 'dashboard'
            
        self.clear_inputs()
    
    def resend_otp(self, instance):
        """Generates and resends a new OTP."""
        app = App.get_running_app()
        app.generate_otp(self.user_email, context=self.context)
        self.show_popup("OTP Sent", "A new OTP has been sent to your email.")
        self.clear_inputs()

    def cancel(self, instance):
        """Cancels the current OTP verification and goes back."""
        app = App.get_running_app()
        app.otps.pop(self.user_email, None)  # Clear the OTP
        app.pending_transaction = None
        self.clear_inputs()
        self.manager.current = 'login'

    def clear_inputs(self):
        self.otp_input.text = ''

    def show_popup(self, title, message):
        """Displays a Kivy popup."""
        popup = Popup(title=title, content=Label(text=message, halign='center', valign='middle'),
                      size_hint=(0.8, 0.4), auto_dismiss=True)
        popup.open()


class BankingApp(App):
    """
    Main Kivy application class.
    Manages screens and holds the currently logged-in user.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_user = None
        self.otps = {}  # Stores OTPs: {'email': {'code': '123456', 'expiry': datetime_object}, ...}
        self.otp_context = '' # 'login', 'signup', or 'transaction'
        self.pending_transaction = None

    def build(self):
        # Set initial window size for desktop
        Window.size = (dp(360), dp(640))
        Window.minimum_width, Window.minimum_height = dp(300), dp(500)
        Window.clearcolor = (0.1, 0.1, 0.1, 1)

        # Initialize database at app startup
        print("Initializing database...")
        if not init_db():
            popup = Popup(title='Database Error',
                          content=Label(text='Could not connect to or initialize the database. Please check your MySQL setup and credentials.',
                                        halign='center', valign='middle'),
                          size_hint=(0.9, 0.5), auto_dismiss=False)
            popup.bind(on_dismiss=lambda x: App.get_running_app().stop())
            popup.open()
            return Widget()

        # Create screen manager
        sm = ScreenManager()

        # Add screens to the manager
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(RegisterScreen(name='register'))
        sm.add_widget(DashboardScreen(name='dashboard'))
        sm.add_widget(SendMoneyScreen(name='send_money'))
        sm.add_widget(HistoryScreen(name='history'))
        sm.add_widget(OTPVerificationScreen(name='otp_verification'))

        # Set the initial screen
        sm.current = 'login'
        return sm
        
    def generate_otp(self, email, context):
        """Generates a 6-digit OTP and stores it with a 5-minute expiry."""
        otp = str(random.randint(100000, 999999))
        expiry_time = datetime.now() + timedelta(minutes=5)
        self.otps[email] = {'code': otp, 'expiry': expiry_time}
        self.otp_context = context
        self.send_otp_placeholder(email, otp)
        
    def send_otp_placeholder(self, email, otp):
        """
        Placeholder for sending an OTP. In a real app, this would use an
        email or SMS service.
        """
        print(f"--- OTP for {email} ({self.otp_context} context) ---")
        print(f"Your OTP is: {otp}")
        print(f"This OTP is valid for 5 minutes.")
        print("------------------------------------------")

    def verify_otp(self, email, otp):
        """Verifies an OTP, checking for correctness and expiry."""
        if email in self.otps:
            stored_otp = self.otps[email]
            if stored_otp['code'] == otp and datetime.now() < stored_otp['expiry']:
                # OTP is correct and not expired. Clear it after use.
                del self.otps[email]
                return True
        return False

    def on_stop(self):
        """Called when the Kivy application is stopped."""
        print("Application stopping.")


if __name__ == '__main__':
    BankingApp().run()
