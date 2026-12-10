
import os
import mysql.connector
from dotenv import load_dotenv
from cryptography.fernet import Fernet, InvalidToken

load_dotenv(".env", override=True)

key = os.getenv("TOKEN_ENCRYPTION_KEY")

if not key:
    print("ERROR: Encryption key is missing.")
    raise SystemExit

try:
    cipher = Fernet(key.encode())
except Exception:
    print("ERROR: Encryption key format is invalid.")
    raise SystemExit

connection = mysql.connector.connect(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME", "spam_detector")
)

cursor = connection.cursor()
cursor.execute(
    "SELECT encrypted_credentials FROM gmail_connections WHERE user_id = 2"
)
row = cursor.fetchone()

if not row:
    print("No Gmail credentials found for user ID 2.")
else:
    try:
        decrypted = cipher.decrypt(row[0].encode())
        print("SUCCESS: Current encryption key matches saved Gmail credentials.")
        print("Credentials are readable.")
    except InvalidToken:
        print("FAILED: Current encryption key does not match saved Gmail credentials.")

cursor.close()
connection.close()
