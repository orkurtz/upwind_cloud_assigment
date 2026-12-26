# Email Phishing Detector on AWS

A small web app that scans an email file for phishing signs, gives it a risk score and saves the result.
It runs on two EC2 instances behind an Application Load Balancer, with an RDS PostgreSQL database.
The AWS environment is created with Terraform.

## Part 1: Phishing detector

Upload a `.txt` or `.eml` file. The app shows a verdict, a score from 0 to 100 and the indicators it found.

| Indicator | What it checks | Points |
|---|---|---|
| Attachment | Dangerous file types and double extensions, like `invoice.pdf.exe` | 40 |
| Sender | The name or domain imitates a known brand, like `paypa1.com` | 30 |
| IP link | A link to an IP address instead of a domain | 30 |
| Authentication | SPF, DKIM or DMARC failed in the email headers | 25 |
| Suspicious domain | Uncommon endings like `.xyz`, or link shorteners | 15 |
| Wording | Urgency, account threats, password or payment requests | 10 per category |

| Score | Verdict |
|---|---|
| 60 or more | Likely phishing |
| 30 to 59 | Suspicious |
| Below 30 | Low risk |

The lists and the points are in `app/rules.json`, so they can be changed without touching the code.

**History Of Actions:** I understood this as a history of scans. The app shows the last 20 scans, with a link to the full result of each one. The email itself is not saved, only the file name and the result.

### Run the detector from the command line

It uses only the Python standard library:

```bash
python app/detector.py samples/phishing.txt
```

### Run the web app locally

You need a local PostgreSQL with a database named `phishing` and a user named `phishing_app`.

```bash
pip install -r app/requirements.txt
export DB_PASSWORD=your-local-password
python app/main.py
```

Then open http://localhost:8080.

## Part 2: AWS architecture

```
              user
               | HTTP :80
              ALB              public subnets, 2 availability zones
             /    \
       :8080/      \:8080
        web-a      web-b       EC2, one in each availability zone
             \    /
              \  / :5432
              RDS              private subnets
```

On first boot, each server runs `user_data.sh`. It downloads the code from this repository, reads the database password from Secrets Manager and starts the app.

### Availability and reliability

- The two servers are in different availability zones.
- The ALB checks `/health` on each server every 10 seconds and sends traffic only to healthy ones.
- systemd restarts the app if it crashes, and starts it again after a reboot.
- The servers keep no data. Scans are in RDS, so a server can be replaced without losing them.

I tested this by stopping `web-a`. The site kept working through `web-b`, the history was still there, and `web-a` became healthy again after I started it.

### Security and permissions

- Each security group allows only the previous step: internet to ALB on 80, ALB to EC2 on 8080, EC2 to RDS on 5432. SSH is closed.
- The database has no public address and its storage is encrypted.
- RDS creates the database password and stores it in Secrets Manager. It is not in the code or in Git.
- The servers use an IAM role instead of access keys. It can only read this one secret and write to this app's logs.

### Monitoring

Everything is on one CloudWatch dashboard named `phishing`:

| Question | Where to look |
|---|---|
| Are the EC2 instances healthy? | `System status` and `Healthy servers` |
| How much CPU do they use? | `CPU of the servers` |
| How many requests reach the ALB? | `RequestCount` |
| Do requests succeed or fail? | 2XX, 3XX, 4XX and 5XX lines |
| Where are the application logs? | `Latest scans`, and the log group `/phishing/app` |

## Deploy

You need Terraform, and AWS credentials configured with `aws configure`. The region is `eu-north-1`.

There are two folders, because RDS takes longer to create and can be prepared before the demo:

- `terraform/base`: network, security groups and RDS
- `terraform/app`: servers, load balancer, IAM role and monitoring

```bash
cd terraform/base
terraform init
terraform apply

cd ../app
terraform init
terraform apply
```

The last command prints `site_url`. The servers need a few more minutes to install the app, so a 502 or 503 error at the beginning is expected.

## Clean up

Destroy `app` first, because it uses the network from `base`:

```bash
cd terraform/app
terraform destroy

cd ../base
terraform destroy
```

Then run `terraform state list` in both folders. It should print nothing.

## Screenshots

**Scan result**

![Scan result](screenshots/scan.png)

**CloudWatch dashboard, with logs from both servers**

![CloudWatch dashboard](screenshots/dashboard.png)

**Healthy servers drops from 2 to 1 when I stopped one server**

![Healthy servers graph](screenshots/healthy-servers.png)

## Known limitations

To keep the project small and cheap, I left these out:

- **RDS runs in one availability zone.** If it fails, the app cannot save or show scans. Multi-AZ would solve this but costs more.
- **HTTP only.** HTTPS needs a domain and a certificate.
- **The servers are in public subnets**, because they download the code from GitHub. Only the ALB can reach them. Private subnets with a NAT Gateway would be better, but cost more.
- **No Auto Scaling.** A server that fails is not replaced automatically.
- **The detector uses fixed rules.** It can miss new kinds of phishing and can flag a normal email.
