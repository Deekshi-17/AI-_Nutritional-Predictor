import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "database" / "app.db"

def query(sql, args=(), fetch=True):
    con = sqlite3.connect(DB, timeout=10)
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            cur = con.execute(sql, args)
            return cur.fetchall() if fetch else cur.lastrowid
    finally:
        con.close()

def foods():
    return pd.read_csv(ROOT / "data" / "indian_food_nutrition.csv").set_index("name")

def init_db():
    con = sqlite3.connect(DB)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
      email TEXT UNIQUE NOT NULL, password BLOB NOT NULL);
    CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY REFERENCES users(id),
      age INTEGER, height REAL, weight REAL, gender TEXT);
    CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
      day TEXT, food TEXT, quantity REAL, unit TEXT);
    CREATE TABLE IF NOT EXISTS results(user_id INTEGER REFERENCES users(id), day TEXT, nutrient TEXT,
      intake REAL, reference REAL, percent REAL, status TEXT, PRIMARY KEY(user_id,day,nutrient));
    """)
    foods().reset_index().to_sql("foods", con, if_exists="replace", index=False)
    con.close()
