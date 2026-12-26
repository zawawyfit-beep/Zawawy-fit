"""SQLite storage layer for Zawawy Fit desktop application."""
from __future__ import annotations
import sqlite3
from pathlib import Path

APP_DIR = Path.home() / "ZawawyFit"
DB_PATH = APP_DIR / "zawawy_fit.db"

SCHEMA = r'''
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
 display_name TEXT NOT NULL, password_hash TEXT NOT NULL, is_owner INTEGER NOT NULL DEFAULT 0,
 is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS roles_permissions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
 permission_key TEXT NOT NULL, allowed INTEGER NOT NULL DEFAULT 0,
 UNIQUE(user_id, permission_key), FOREIGN KEY(user_id) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS customers (
 id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
 gender TEXT NOT NULL CHECK(gender IN ('ذكر','أنثى')), age INTEGER NOT NULL CHECK(age > 0),
 height_cm REAL NOT NULL CHECK(height_cm > 0), phone TEXT, city TEXT, country TEXT,
 chronic_condition INTEGER NOT NULL DEFAULT 0, chronic_details TEXT,
 starting_weight REAL, starting_weight_date TEXT, registered_at TEXT NOT NULL,
 notes TEXT, is_withdrawn INTEGER NOT NULL DEFAULT 0, withdrawn_at TEXT, withdrawal_reason TEXT,
 created_by INTEGER, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE INDEX IF NOT EXISTS idx_customers_name ON customers(full_name);
CREATE TABLE IF NOT EXISTS body_measurements (
 id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL, measured_at TEXT NOT NULL,
 weight REAL, skeletal_muscle_mass REAL, body_fat_mass REAL, body_fat_percent REAL,
 total_body_water REAL, visceral_fat_level REAL, bmi REAL, whr REAL, extra_json TEXT,
 created_by INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(customer_id) REFERENCES customers(id), FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE INDEX IF NOT EXISTS idx_measurements_customer_date ON body_measurements(customer_id, measured_at);
CREATE TABLE IF NOT EXISTS services (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, is_active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS packages (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, tier TEXT, currency TEXT NOT NULL,
 duration_days INTEGER NOT NULL, price REAL NOT NULL DEFAULT 0, freeze_limit INTEGER NOT NULL DEFAULT 0,
 is_active INTEGER NOT NULL DEFAULT 1, notes TEXT
);
CREATE TABLE IF NOT EXISTS package_services (
 package_id INTEGER NOT NULL, service_id INTEGER NOT NULL,
 PRIMARY KEY(package_id, service_id), FOREIGN KEY(package_id) REFERENCES packages(id),
 FOREIGN KEY(service_id) REFERENCES services(id)
);
CREATE TABLE IF NOT EXISTS subscriptions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL, package_id INTEGER,
 package_name_snapshot TEXT NOT NULL, currency TEXT NOT NULL, start_date TEXT NOT NULL,
 duration_days INTEGER NOT NULL, base_price REAL NOT NULL DEFAULT 0, discount REAL NOT NULL DEFAULT 0,
 agreed_total REAL NOT NULL DEFAULT 0, paid_total REAL NOT NULL DEFAULT 0,
 status TEXT NOT NULL DEFAULT 'active', renewal_notifications_paused INTEGER NOT NULL DEFAULT 0,
 notes TEXT, created_by INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(customer_id) REFERENCES customers(id), FOREIGN KEY(package_id) REFERENCES packages(id),
 FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS subscription_freezes (
 id INTEGER PRIMARY KEY AUTOINCREMENT, subscription_id INTEGER NOT NULL, start_date TEXT NOT NULL,
 days INTEGER NOT NULL, reason TEXT, created_by INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(subscription_id) REFERENCES subscriptions(id), FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS payments (
 id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL, subscription_id INTEGER,
 amount REAL NOT NULL CHECK(amount >= 0), currency TEXT NOT NULL, payment_method TEXT NOT NULL,
 paid_at TEXT NOT NULL, note TEXT, created_by INTEGER,
 FOREIGN KEY(customer_id) REFERENCES customers(id), FOREIGN KEY(subscription_id) REFERENCES subscriptions(id),
 FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS expenses (
 id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL, amount_egp REAL NOT NULL CHECK(amount_egp >= 0),
 payment_method TEXT, expense_date TEXT NOT NULL, description TEXT, created_by INTEGER,
 FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS customer_notes (
 id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL, note TEXT NOT NULL,
 created_by INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(customer_id) REFERENCES customers(id), FOREIGN KEY(created_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS notifications (
 id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER, kind TEXT NOT NULL,
 message TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 snoozed_until TEXT, is_read INTEGER NOT NULL DEFAULT 0, is_cleared INTEGER NOT NULL DEFAULT 0,
 FOREIGN KEY(customer_id) REFERENCES customers(id)
);
CREATE TABLE IF NOT EXISTS audit_log (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT NOT NULL,
 entity_type TEXT NOT NULL, entity_id INTEGER, old_values TEXT, new_values TEXT,
 happened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS app_settings (
 setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS imported_update_files (
 id INTEGER PRIMARY KEY AUTOINCREMENT, file_fingerprint TEXT NOT NULL UNIQUE,
 imported_by INTEGER, imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(imported_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS sync_change_queue (
 id INTEGER PRIMARY KEY AUTOINCREMENT, entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL,
 operation TEXT NOT NULL, payload_json TEXT NOT NULL, changed_by INTEGER,
 changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, exported INTEGER NOT NULL DEFAULT 0,
 FOREIGN KEY(changed_by) REFERENCES users(id)
);
'''

def connect():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    return con

def initialize():
    with connect() as con:
        con.executescript(SCHEMA)
        defaults = {
            'language': 'ar', 'theme': 'dark', 'font_size': 'medium',
            'date_format': 'DD/MM/YYYY', 'time_format': '12h',
            'auto_lock_minutes': '15', 'default_currency_egyptian': 'EGP',
            'default_currency_arab': 'SAR', 'default_currency_foreign': 'EUR'
        }
        con.executemany('INSERT OR IGNORE INTO app_settings(setting_key, setting_value) VALUES (?,?)', defaults.items())
