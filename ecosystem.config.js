module.exports = {
  apps: [{
    name: 'csense-rtsp-manager',
    script: 'python3',
    args: 'public_camera_access/rtsp_stream_manager.py',
    cwd: '/var/www/csense',
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G',
    env: {
      NODE_ENV: 'production',
      PORT: '8054',
      LOG_LEVEL: 'info'
    },
    error_file: '/var/log/csense/rtsp-manager-error.log',
    out_file: '/var/log/csense/rtsp-manager-out.log',
    log_file: '/var/log/csense/rtsp-manager.log',
    time: true
  }]
};
