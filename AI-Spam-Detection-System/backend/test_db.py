import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

# TEMPORARY DEBUG CODE
print("DEBUG .env path:", Path(__file__).resolve().parent / ".env")
print("DEBUG DB_HOST:", os.getenv("DB_HOST"))
print("DEBUG DB_NAME:", os.getenv("DB_NAME"))
print("DEBUG DB_USER:", os.getenv("DB_USER"))
print("DEBUG DB_PASSWORD is set:", bool(os.getenv("DB_PASSWORD")))


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "spam_detection_db"),
        user=os.getenv("DB_USER", "spam_app"),
        password=os.getenv("DB_PASSWORD", ""),
        connection_timeout=5,
    )


def test_connection():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE(), VERSION()")
        result = cursor.fetchone()

        print("Connected to database:", result[0])
        print("MySQL version:", result[1])

        cursor.close()
    finally:
        connection.close()


if __name__ == "__main__":
    test_connection()
    