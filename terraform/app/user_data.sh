#!/bin/bash
dnf install -y git python3-pip amazon-cloudwatch-agent
git clone https://github.com/orkurtz/upwind_cloud_assigment.git /opt/phishing
pip3 install -r /opt/phishing/app/requirements.txt

cat > /opt/phishing/start.sh <<'EOF'
#!/bin/bash
export DB_HOST="${db_address}"
export DB_PASSWORD=$(aws secretsmanager get-secret-value \
  --region eu-north-1 \
  --secret-id "${db_secret_arn}" \
  --query SecretString --output text \
  | python3 -c "import json, sys; print(json.load(sys.stdin)['password'])")

cd /opt/phishing/app
exec /usr/local/bin/gunicorn --workers 2 --bind 0.0.0.0:8080 main:app
EOF
chmod +x /opt/phishing/start.sh

cat > /etc/systemd/system/phishing.service <<'EOF'
[Unit]
After=network-online.target
Wants=network-online.target

[Service]
User=ec2-user
ExecStart=/opt/phishing/start.sh
Restart=always
RestartSec=5

StandardOutput=append:/var/log/phishing.log
StandardError=append:/var/log/phishing.log

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now phishing


cat > /opt/phishing/agent.json <<'EOF'
{
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [{
          "file_path": "/var/log/phishing.log",
          "log_group_name": "/phishing/app",
          "log_stream_name": "{instance_id}"
        }]
      }
    }
  }
}
EOF

/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config -m ec2 -s -c file:/opt/phishing/agent.json