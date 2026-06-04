// MongoDB initialization script for Docker
db = db.getSiblingDB('csense_crm');

// Create collections
db.createCollection('users');
db.createCollection('customers');
db.createCollection('devices');
db.createCollection('alerts');
db.createCollection('subscriptions');

// Create indexes for better performance
db.users.createIndex({ "email": 1 }, { unique: true });
db.customers.createIndex({ "email": 1 }, { unique: true });
db.devices.createIndex({ "device_id": 1 }, { unique: true });
db.devices.createIndex({ "customer_id": 1 });
db.alerts.createIndex({ "device_id": 1 });
db.alerts.createIndex({ "customer_id": 1 });
db.alerts.createIndex({ "timestamp": -1 });
db.alerts.createIndex({ "type": 1 });
db.alerts.createIndex({ "severity": 1 });
db.subscriptions.createIndex({ "customer_id": 1 }, { unique: true });

// Create admin user (password: admin123)
db.users.insertOne({
  email: "admin@csense.ai",
  full_name: "System Administrator",
  role: "admin",
  is_active: true,
  hashed_password: "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj2i.Y5.Y5YG", // admin123
  created_at: new Date(),
  updated_at: new Date()
});

print("Database initialized successfully with collections, indexes, and admin user.");
print("Admin credentials: admin@csense.ai / admin123");
