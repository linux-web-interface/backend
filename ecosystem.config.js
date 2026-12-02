module.exports = {
  apps: [
    {
      name: "lwi-backend",
      script: "venv/bin/gunicorn",
      args: [
        "-w", "1",
        "-b", "0.0.0.0:5000",
        "-k", "gevent",
        "app:app",
      ],
      interpreter: "none",
      cwd: "/opt/lwi-be",
      instances: 1,
      autorestart: true,
      watch: false,
      env: {
        FLASK_ENV: "production",
        PYTHONUNBUFFERED: "1",
      },
    },
    {
      name: "lwi-scanner",
      script: "venv/bin/python",
      args: "-m workers.scanner_worker",
      interpreter: "none",
      cwd: "/opt/lwi-be",
      instances: 1,
      autorestart: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
  ],
};
