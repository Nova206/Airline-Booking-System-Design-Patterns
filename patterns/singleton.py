"""
ПАТТЕРН: SINGLETON (Creational)
Класс Database существует в единственном экземпляре.
Все части приложения получают одно и то же подключение к SQLite.
"""
import os
import sqlite3


class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._setup()
        return cls._instance

    def _setup(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        os.makedirs(os.path.join(base_dir, "database"), exist_ok=True)
        self.path = os.path.join(base_dir, "database", "airport.db")
        self.create_tables()

    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def create_tables(self):
        conn = self.connect()
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'passenger',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS flights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            flight_number TEXT NOT NULL,
            airline TEXT NOT NULL,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            dest_airport TEXT,
            departure TEXT NOT NULL,
            arrival TEXT NOT NULL,
            arrival_day_offset INTEGER NOT NULL DEFAULT 0,
            duration TEXT,
            is_international INTEGER NOT NULL DEFAULT 0,
            stops INTEGER NOT NULL DEFAULT 0,
            layover_city TEXT,
            layover_duration TEXT,
            baggage TEXT,
            hand_luggage TEXT,
            total_seats INTEGER NOT NULL DEFAULT 150,
            status TEXT NOT NULL DEFAULT 'scheduled',
            delay_minutes INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS flight_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            flight_id INTEGER NOT NULL,
            class_name TEXT NOT NULL,
            price INTEGER NOT NULL,
            FOREIGN KEY (flight_id) REFERENCES flights(id)
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            flight_id INTEGER NOT NULL,
            class_name TEXT NOT NULL,
            passengers_count INTEGER NOT NULL,
            total_price INTEGER NOT NULL DEFAULT 0,
            total_discount INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'created',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (flight_id) REFERENCES flights(id)
        );

        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            birth_date TEXT NOT NULL,
            seat TEXT NOT NULL,
            services TEXT,
            base_price INTEGER NOT NULL,
            discount_percent INTEGER NOT NULL DEFAULT 0,
            final_price INTEGER NOT NULL,
            FOREIGN KEY (booking_id) REFERENCES bookings(id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
         CREATE TABLE IF NOT EXISTS service_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_key TEXT NOT NULL UNIQUE,
            price_dom INTEGER NOT NULL DEFAULT 0,
            price_intl INTEGER NOT NULL DEFAULT 0,
            is_active INTEGER NOT NULL DEFAULT 1
        );                  
         """)
        try:        # Stage 5: notification type (delay, cancel, payment ...)
            conn.execute("ALTER TABLE notifications ADD COLUMN kind TEXT NOT NULL DEFAULT 'info'")
        except sqlite3.OperationalError:
            pass    # the column already exists
        conn.commit()
        conn.executemany(
            """
            INSERT OR IGNORE INTO service_prices
            (service_key, price_dom, price_intl)
            VALUES (?, ?, ?)
            """,
              [
                  ("baggage", 7000, 15000),
                  ("meal", 3500, 3500),
                  ("priority", 2500, 2500),
                  ("insurance", 2000, 3000),
                  ]
        )
        conn.commit()          # without commit the default service prices are lost
        conn.close()