# MongoDB Security & Backup Guide - C.SENSE Production

## 📋 Overview
This document provides complete instructions for MongoDB security configuration, encrypted backup system, and disaster recovery procedures for the C.SENSE production environment.

**Last Updated:** November 2025  
**Version:** 2.0 (Post-Ransomware Security Hardening)

---

## 🛡️ SECURITY CONFIGURATION

### MongoDB Configuration File
**Location:** `/etc/mongod.conf`

```yaml
# Network interfaces
net:
  port: 27017
  bindIp: 127.0.0.1  # LOCALHOST ONLY - CRITICAL SECURITY

# Security
security:
  authorization: enabled  # AUTHENTICATION REQUIRED

# Storage
storage:
  dbPath: /var/lib/mongodb
  journal:
    enabled: true

# System log
systemLog:
  destination: file
  logAppend: true
  path: /var/log/mongodb/mongod.log

# Process management
processManagement:
  fork: true
  pidFilePath: /var/run/mongodb/mongod.pid
```

### User Accounts

#### Admin User
- **Username:** `csense_admin`
- **Password:** `YourSuperSecurePassword123!@#`
- **Database:** `admin`
- **Roles:** `userAdminAnyDatabase`, `dbAdminAnyDatabase`, `readWriteAnyDatabase`

#### Application User
- **Username:** `csense_app`
- **Password:** `AnotherSecurePassword456!@#`
- **Database:** `csense_production_db`
- **Roles:** `readWrite`

### Connection Strings

#### Admin Connection
```bash
mongosh -u "csense_admin" -p "YourSuperSecurePassword123!@#" --authenticationDatabase "admin"
```

#### Application Connection
```javascript
mongodb://csense_app:AnotherSecurePassword456!@#@localhost:27017/csense_production_db
```

---

## 💾 BACKUP SYSTEM

### Backup Configuration

#### Backup Script Location
- **Script:** `/usr/local/bin/mongo_backup.sh`
- **Backup Directory:** `/backups/`
- **Log File:** `/var/log/secure_backup.log`

#### Backup Features
- ✅ **Encrypted backups** using GPG AES256
- ✅ **Authenticated connections** to MongoDB
- ✅ **Automatic cleanup** (30-day retention)
- ✅ **Scheduled execution** (every 6 hours)
- ✅ **Compressed archives** using gzip

#### Backup Schedule
```bash
# Cron job runs every 6 hours
0 */6 * * * /usr/local/bin/mongo_backup.sh >> /var/log/secure_backup.log 2>&1
```

#### Backup File Naming
```
csense_backup_YYYYMMDD_HHMMSS.archive.gpg
```

Example: `csense_backup_20251125_142344.archive.gpg`

### Encryption Details
- **Algorithm:** AES256
- **Passphrase:** `YourEncryptionPassphrase123!`
- **Tool:** GPG (GNU Privacy Guard)

---

## 🔄 BACKUP OPERATIONS

### Manual Backup Creation
```bash
# Run backup script manually
sudo /usr/local/bin/mongo_backup.sh

# Check backup creation
sudo ls -la /backups/csense_backup_*.gpg
```

### View Backup Logs
```bash
# View recent backup activity
sudo tail -20 /var/log/secure_backup.log

# Monitor backup in real-time
sudo tail -f /var/log/secure_backup.log
```

### Check Backup Status
```bash
# List all encrypted backups
sudo ls -la /backups/

# Check backup file sizes
sudo du -h /backups/csense_backup_*.gpg

# Count number of backups
sudo ls -1 /backups/csense_backup_*.gpg | wc -l
```

---

## 🚨 DISASTER RECOVERY

### Complete Database Restoration

#### Step 1: Stop Application Services
```bash
# Stop your application
sudo systemctl stop csense-backend
sudo pm2 stop all
```

#### Step 2: List Available Backups
```bash
# Show all encrypted backups with timestamps
sudo ls -la /backups/csense_backup_*.gpg
```

#### Step 3: Restore from Encrypted Backup
```bash
# Use the restore script
sudo /usr/local/bin/restore_backup.sh /backups/csense_backup_YYYYMMDD_HHMMSS.archive.gpg

# Example:
sudo /usr/local/bin/restore_backup.sh /backups/csense_backup_20251125_142344.archive.gpg
```

#### Step 4: Verify Restoration
```bash
# Connect to MongoDB and verify data
mongosh -u "csense_admin" -p "YourSuperSecurePassword123!@#" --authenticationDatabase "admin"

# In MongoDB shell:
use csense_production_db
show collections
db.users.countDocuments()
db.cameras.countDocuments()
exit
```

#### Step 5: Restart Application Services
```bash
# Start your application
sudo systemctl start csense-backend
pm2 start all
```

### Manual Decryption and Restoration

If the restore script is unavailable:

```bash
# Decrypt backup manually
gpg --batch --yes --passphrase "YourEncryptionPassphrase123!" \
    --decrypt /backups/csense_backup_YYYYMMDD_HHMMSS.archive.gpg > /tmp/restore.archive

# Restore to MongoDB
mongorestore \
  --host localhost:27017 \
  --username csense_admin \
  --password "YourSuperSecurePassword123!@#" \
  --authenticationDatabase admin \
  --archive=/tmp/restore.archive \
  --gzip \
  --drop

# Clean up temporary file
rm /tmp/restore.archive
```

---

## 🔧 MAINTENANCE OPERATIONS

### User Management

#### Create New User
```javascript
// Connect as admin
use admin

// Create new user
db.createUser({
  user: "new_username",
  pwd: "secure_password",
  roles: ["readWrite"]
})
```

#### Change User Password
```javascript
// Connect as admin
use admin

// Change password
db.changeUserPassword("username", "new_secure_password")
```

#### List All Users
```javascript
// Connect as admin
use admin
db.system.users.find().pretty()
```

### Database Operations

#### Check Database Size
```javascript
use csense_production_db
db.stats()
```

#### Compact Database
```javascript
use csense_production_db
db.runCommand({compact: "collection_name"})
```

#### Create Index
```javascript
use csense_production_db
db.collection_name.createIndex({field_name: 1})
```

---

## 📊 MONITORING & TROUBLESHOOTING

### Security Monitoring

#### Check MongoDB Connections
```bash
# Verify MongoDB only listens on localhost
netstat -tulpn | grep :27017

# Should show: 127.0.0.1:27017 (localhost only)
```

#### Monitor Failed Authentication Attempts
```bash
# Check MongoDB logs for failed logins
sudo grep "Authentication failed" /var/log/mongodb/mongod.log

# Monitor in real-time
sudo tail -f /var/log/mongodb/mongod.log | grep -i "auth"
```

#### Firewall Status
```bash
# Check firewall rules
sudo ufw status verbose

# Ensure port 27017 is blocked from external access
```

### Backup Monitoring

#### Check Backup Health
```bash
# Run security monitor
sudo /opt/security-monitor.sh

# Check recent backups
sudo ls -lt /backups/csense_backup_*.gpg | head -5

# Verify backup sizes (should be > 200 bytes)
sudo ls -lh /backups/csense_backup_*.gpg
```

#### Test Backup Integrity
```bash
# Test GPG decryption without restoring
gpg --batch --yes --passphrase "YourEncryptionPassphrase123!" \
    --decrypt /backups/csense_backup_LATEST.archive.gpg > /dev/null

echo $?  # Should return 0 if successful
```

### Common Issues

#### Issue: Backup Files Too Small (< 1KB)
**Cause:** MongoDB authentication failure or empty database  
**Solution:** Check MongoDB credentials in backup script

#### Issue: GPG Decryption Fails
**Cause:** Wrong passphrase or corrupted backup file  
**Solution:** Verify passphrase and try different backup file

#### Issue: MongoDB Connection Refused
**Cause:** MongoDB not running or wrong configuration  
**Solution:** 
```bash
sudo systemctl status mongod
sudo systemctl start mongod
```

#### Issue: Authentication Failed
**Cause:** Wrong username/password or user doesn't exist  
**Solution:** Verify user credentials and recreate if necessary

---

## 🚨 EMERGENCY PROCEDURES

### Emergency Contacts
- **System Administrator:** [Your Contact Information]
- **Database Administrator:** [Your Contact Information]
- **Emergency Hotline:** [Emergency Number]

### Critical Information
- **Backup Location:** `/backups/`
- **Encryption Passphrase:** `YourEncryptionPassphrase123!`
- **Admin Username:** `csense_admin`
- **Admin Password:** `YourSuperSecurePassword123!@#`
- **Restore Script:** `/usr/local/bin/restore_backup.sh`

### Emergency Recovery Checklist
1. ☐ Identify the issue (data loss, corruption, ransomware)
2. ☐ Stop all application services immediately
3. ☐ List available backups: `sudo ls -la /backups/`
4. ☐ Choose most recent good backup
5. ☐ Run restore script: `sudo /usr/local/bin/restore_backup.sh [backup_file]`
6. ☐ Verify data integrity
7. ☐ Restart application services
8. ☐ Test application functionality
9. ☐ Document incident and lessons learned

### Security Incident Response
1. ☐ Immediately change all MongoDB passwords
2. ☐ Check firewall rules: `sudo ufw status`
3. ☐ Review authentication logs: `sudo grep "auth" /var/log/mongodb/mongod.log`
4. ☐ Scan for unauthorized access
5. ☐ Update security measures
6. ☐ Create incident report

---

## 📝 CHANGE LOG

### Version 2.0 (November 2025)
- Added GPG encryption for all backups
- Implemented authentication-based backup system
- Enhanced security configuration
- Added comprehensive monitoring procedures
- Created emergency recovery procedures

### Version 1.0 (November 2025)
- Initial documentation
- Basic backup configuration
- Security hardening implementation

---

## 📞 SUPPORT

For technical support or questions regarding this documentation:
- **Email:** [Your Support Email]
- **Documentation Location:** `/csense/Documentation/`
- **Backup Scripts:** `/usr/local/bin/`
- **Configuration Files:** `/etc/mongod.conf`

**Remember: Always test restore procedures in a non-production environment first!**