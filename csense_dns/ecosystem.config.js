module.exports = {
  apps: [{
    name: 'csense-ddns',
    script: 'ddns_server.py',
    cwd: '/var/www/csense/csense_dns',
    interpreter: '/var/www/csense/csense_dns/venv/bin/python3',
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G'
  }]
};
