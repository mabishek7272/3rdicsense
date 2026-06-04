from pymongo import MongoClient
import bcrypt
import os
from dotenv import load_dotenv

load_dotenv('.env.production')

# Connect to database
MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
client = MongoClient(MONGODB_URL)
db = client['csense_production_db']

emails_to_reset = [
    'admin@csense.ai',
    'admin@csense.com',
    'demo-gorgegroups@csense.com'
]

new_password = "password123"
hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

print("Checking and resetting passwords...")

for email in emails_to_reset:
    user = db.users.find_one({"email": email})
    if user:
        db.users.update_one({"email": email}, {"$set": {"password": hashed_password}})
        print(f"✅ Password for {email} has been reset to: {new_password}")
    else:
        print(f"❌ User not found: {email}")

client.close()
