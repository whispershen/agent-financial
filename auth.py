from datetime import datetime, timedelta
from typing import Optional
import sqlite3
import bcrypt
import jwt
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

DB_PATH = "./financial_data.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_database():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('enterprise', 'regulator', 'investor')),
            full_name TEXT,
            company_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()


def create_user(username: str, password: str, role: str, full_name: str = None, company_name: str = None) -> dict:
    init_auth_database()
    
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO users (username, password_hash, role, full_name, company_name)
            VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, role, full_name, company_name))
        
        conn.commit()
        user_id = cursor.lastrowid
        
        return {
            "id": user_id,
            "username": username,
            "role": role,
            "full_name": full_name,
            "company_name": company_name
        }
    except sqlite3.IntegrityError:
        raise ValueError("用户名已存在")
    finally:
        conn.close()


def verify_user(username: str, password: str) -> Optional[dict]:
    init_auth_database()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        return None
    
    if bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
        return {
            "id": user['id'],
            "username": user['username'],
            "role": user['role'],
            "full_name": user['full_name'],
            "company_name": user['company_name']
        }
    
    return None


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def get_user_by_id(user_id: int) -> Optional[dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, username, role, full_name, company_name FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return dict(user)
    return None


def check_username_exists(username: str) -> bool:
    init_auth_database()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE username = ?", (username,))
    count = cursor.fetchone()[0]
    conn.close()
    
    return count > 0


def init_test_users():
    init_auth_database()
    
    test_users = [
        {"username": "executive", "password": "123456", "role": "enterprise", "full_name": "企业高管", "company_name": "测试企业"},
        {"username": "regulator", "password": "123456", "role": "regulator", "full_name": "监管人员", "company_name": "监管部门"},
        {"username": "investor", "password": "123456", "role": "investor", "full_name": "投资者", "company_name": "个人投资者"},
    ]
    
    for user in test_users:
        if not check_username_exists(user["username"]):
            create_user(**user)
            print(f"Created user: {user['username']} ({user['role']})")
        else:
            print(f"User already exists: {user['username']}")


if __name__ == "__main__":
    init_test_users()
