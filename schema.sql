-- SQLite database schema for Advanced Safe Ransomware Simulation and Recovery System
-- The application creates these tables automatically on first launch.

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    filename TEXT,
    timestamp TEXT NOT NULL,
    username TEXT,
    details TEXT
);

CREATE TABLE IF NOT EXISTS statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT,
    scanned_files INTEGER DEFAULT 0,
    encrypted_files INTEGER DEFAULT 0,
    decrypted_files INTEGER DEFAULT 0,
    encryption_time REAL DEFAULT 0,
    decryption_time REAL DEFAULT 0,
    success_rate REAL DEFAULT 0,
    most_file_type TEXT,
    timestamp TEXT NOT NULL,
    username TEXT
);

CREATE TABLE IF NOT EXISTS keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key_identifier TEXT UNIQUE NOT NULL,
    creation_time TEXT NOT NULL,
    status TEXT NOT NULL,
    encrypted_key_path TEXT,
    metadata_json TEXT,
    username TEXT
);

CREATE TABLE IF NOT EXISTS file_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key_identifier TEXT,
    original_rel_path TEXT NOT NULL,
    encrypted_rel_path TEXT NOT NULL,
    file_hash TEXT,
    original_size INTEGER,
    original_mtime REAL,
    original_mode INTEGER,
    file_type TEXT,
    status TEXT NOT NULL,
    encrypted_at TEXT,
    decrypted_at TEXT,
    error TEXT,
    FOREIGN KEY (key_identifier) REFERENCES keys(key_identifier)
);

CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_file_records_key ON file_records(key_identifier);
CREATE INDEX IF NOT EXISTS idx_file_records_status ON file_records(status);
