# C.SENSE CRM

Simple CRM system for C.SENSE platform.

## Setup

1. **Install at `/var/www/csense/C_sense_CRM`**
2. **Run setup:**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

3. **Start services:**
   ```bash
   # Backend (port 8007)
   cd backend
   python main.py

   # Frontend (port 3001)  
   cd frontend
   npm install
   npm run build
   npm run preview
   ```

4. **Setup nginx:**
   ```bash
   sudo cp nginx-location.conf /etc/nginx/sites-available/crm.csense.airivu.in
   sudo ln -s /etc/nginx/sites-available/crm.csense.airivu.in /etc/nginx/sites-enabled/
   sudo nginx -t && sudo systemctl reload nginx
   ```

## Access

- **URL**: https://crm.csense.airivu.in
- **Admin**: admin@csense.ai / admin123

## Ports

- Backend: 8008
- Frontend: 3001