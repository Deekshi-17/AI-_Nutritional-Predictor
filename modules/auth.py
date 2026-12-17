import re, sqlite3
import bcrypt
from database.database import query

def register(name, email, pw, confirm):
    email = email.strip().lower()
    if not name.strip(): return "Enter your full name."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email): return "Enter a valid email address."
    if not 8 <= len(pw.encode()) <= 72: return "Password must be 8 to 72 characters."
    if pw != confirm: return "Passwords do not match."
    try:
        query("INSERT INTO users(name,email,password) VALUES(?,?,?)",
              (name.strip(), email, bcrypt.hashpw(pw.encode(), bcrypt.gensalt())), False)
    except sqlite3.IntegrityError:
        return "This email is already registered."

def login(email, pw):
    rows = query("SELECT id,name,password FROM users WHERE email=?", (email.strip().lower(),))
    if rows and len(pw.encode()) <= 72 and bcrypt.checkpw(pw.encode(), rows[0][2]):
        return rows[0][:2]
