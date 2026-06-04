#!/bin/bash

# Simple CRM Setup Script
echo "Setting up C.SENSE CRM..."

# Sync existing data
cd backend
python sync_data.py

# Create admin user
python create_admin_user.py

echo "CRM setup complete!"
echo "Admin: admin@csense.ai / admin123"