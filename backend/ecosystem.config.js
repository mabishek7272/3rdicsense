module.exports = {
  apps: [{
    name: 'csense-detection-secure',
    script: 'detection_service_fixed.py',
    interpreter: './venv/bin/python',
    cwd: '/var/www/csense/backend',
    env_file: '.env.production',
    env: {
      NODE_ENV: 'production'
    },
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G',
    error_file: '/home/ubuntu/.pm2/logs/csense-detection-secure-error.log',
    out_file: '/home/ubuntu/.pm2/logs/csense-detection-secure-out.log',
    log_file: '/home/ubuntu/.pm2/logs/csense-detection-secure.log'
  }]
};