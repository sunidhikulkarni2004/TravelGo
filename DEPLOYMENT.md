# TravelGo – AWS EC2 Deployment Guide

## Prerequisites
- AWS Account with EC2 + DynamoDB + SNS access
- EC2 instance: Ubuntu 22.04 LTS, t3.micro or above
- Security Groups: Allow TCP 22 (SSH), 80 (HTTP), 443 (HTTPS)

---

## 1. Launch EC2 & SSH In

```bash
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>
```

## 2. Install Dependencies

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv nginx git
```

## 3. Clone & Set Up Project

```bash
cd /home/ubuntu
git clone https://github.com/yourusername/travelgo.git
cd travelgo
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 4. Configure Environment Variables

```bash
cp .env.example .env
nano .env
```

Fill in real AWS credentials and set `USE_MOCK_DATA=false`:

```env
SECRET_KEY=<your-strong-secret-key>
AWS_ACCESS_KEY_ID=<your-aws-access-key>
AWS_SECRET_ACCESS_KEY=<your-aws-secret-key>
AWS_REGION=us-east-1
USE_MOCK_DATA=false
USERS_TABLE=TravelGo_Users
TRANSPORT_TABLE=TravelGo_TransportListings
HOTELS_TABLE=TravelGo_Hotels
BOOKINGS_TABLE=TravelGo_Bookings
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:<account-id>:TravelGo-Notifications
```

## 5. Create DynamoDB Tables

Run once (creates all tables):
```bash
source venv/bin/activate
python3 -c "from services.dynamodb_service import init_tables; init_tables(); print('Tables created!')"
```

## 6. Create SNS Topic

```bash
aws sns create-topic --name TravelGo-Notifications --region us-east-1
# Copy the returned TopicArn into .env SNS_TOPIC_ARN
aws sns subscribe \
  --topic-arn <TopicArn> \
  --protocol email \
  --notification-endpoint admin@yourdomain.com
```

## 7. Run with Gunicorn

Test:
```bash
gunicorn --bind 0.0.0.0:5000 --workers 3 app:app
```

Create a systemd service for auto-restart:
```bash
sudo nano /etc/systemd/system/travelgo.service
```

```ini
[Unit]
Description=TravelGo Flask App
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/travelgo
Environment="PATH=/home/ubuntu/travelgo/venv/bin"
EnvironmentFile=/home/ubuntu/travelgo/.env
ExecStart=/home/ubuntu/travelgo/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/home/ubuntu/travelgo/travelgo.sock \
    app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl start travelgo
sudo systemctl enable travelgo
sudo systemctl status travelgo
```

## 8. Nginx Reverse Proxy

```bash
sudo nano /etc/nginx/sites-available/travelgo
```

```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    location / {
        include proxy_params;
        proxy_pass http://unix:/home/ubuntu/travelgo/travelgo.sock;
    }

    location /static/ {
        alias /home/ubuntu/travelgo/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    access_log  /var/log/nginx/travelgo_access.log;
    error_log   /var/log/nginx/travelgo_error.log;
}
```

```bash
sudo ln -s /etc/nginx/sites-available/travelgo /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## 9. SSL with Let's Encrypt (Optional)

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

---

## 10. AWS CloudWatch Logging

Install the CloudWatch agent:
```bash
sudo apt install -y amazon-cloudwatch-agent
```

Configure `/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json`:

```json
{
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "file_path": "/var/log/nginx/travelgo_access.log",
            "log_group_name": "TravelGo-Logs",
            "log_stream_name": "nginx-access"
          },
          {
            "file_path": "/var/log/nginx/travelgo_error.log",
            "log_group_name": "TravelGo-Logs",
            "log_stream_name": "nginx-error"
          }
        ]
      }
    }
  },
  "metrics": {
    "namespace": "TravelGo",
    "metrics_collected": {
      "cpu": { "measurement": ["cpu_usage_idle"], "metrics_collection_interval": 60 },
      "mem": { "measurement": ["mem_used_percent"], "metrics_collection_interval": 60 }
    }
  }
}
```

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
    -a fetch-config -m ec2 \
    -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json -s
```

---

## IAM Permissions Required

Attach a role to the EC2 instance with:
- `AmazonDynamoDBFullAccess`
- `AmazonSNSFullAccess`
- `CloudWatchLogsFullAccess`

---

## Quick Start Summary

| Step | Command |
|------|---------|
| Start app | `sudo systemctl start travelgo` |
| Stop app | `sudo systemctl stop travelgo` |
| View logs | `journalctl -u travelgo -f` |
| Reload after code change | `sudo systemctl restart travelgo` |
| Nginx reload | `sudo systemctl reload nginx` |
