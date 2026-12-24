# HOSTEL HUB – Beginner Flask + MySQL + AWS Project

## 1. What this project does
- Admin login with hashed password
- Dashboard totals
- Add, search, edit and delete students
- Add rooms, allocate rooms and vacate rooms
- Record paid/pending hostel fees
- Submit and resolve student complaints
- Public complaint form at `/submit-complaint`

## 2. Requirements
Python 3.10 or newer, MySQL Server for local testing, and a web browser.

## 3. Install and run locally (Windows)
1. Install Python and MySQL Server.
2. Open Command Prompt in this `Hostel_Hub` folder.
3. Create a virtual environment:
   `py -m venv venv`
4. Activate it:
   `venv\Scripts\activate`
5. Install packages:
   `pip install -r requirements.txt`
6. Copy `.env.example` to `.env`.
7. Edit `.env` with your local MySQL host, username and password. Set a long random `FLASK_SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD`.
8. In MySQL Workbench or the MySQL command line, run `schema.sql`.
9. Start the app:
   `python app.py`
10. Open `http://127.0.0.1:5000`.

The first run creates the tables if they do not exist and creates the admin account from `ADMIN_USERNAME` and `ADMIN_PASSWORD` if that username is not already present. The password is stored as a Werkzeug password hash, not plain text.

## 4. Sample data
`schema.sql` adds four rooms and three example students. Run the sample INSERT statements only once, or use `INSERT IGNORE` as provided. Sample student register numbers:
- IT2026001 – Arun Kumar
- IT2026002 – Priya S
- CSE2026001 – Kavin R

## 5. Database tables
- `Admin`: admin login and password hash
- `Students`: student details and optional room foreign key
- `Rooms`: room number, capacity and availability status
- `Fees`: fee amount, payment date and Paid/Pending status
- `Complaints`: complaint text, status and creation time

## 6. AWS deployment overview

### A. Create an RDS MySQL database
1. In AWS Console, open Amazon RDS → Create database.
2. Choose Standard create, MySQL, and a supported MySQL version.
3. For a student demo, choose a small eligible instance and configure storage conservatively. Check the current AWS Free Tier/Free Plan eligibility and pricing before creating resources.
4. Set database name to `hostel_hub` if the console offers an initial database field; otherwise create it later using `schema.sql`.
5. Set a strong master username/password. Do not use the master account for the application in a real deployment; create a separate database user with only the required permissions.
6. Under Connectivity, choose the same VPC that you will use for EC2. Set **Public access = No**.
7. Create an RDS security group allowing inbound MySQL TCP port 3306 **only from the EC2 security group**, not from `0.0.0.0/0`.
8. Wait until RDS status is Available. Copy its endpoint from Connectivity & security.

### B. Create EC2
1. Open EC2 → Launch instance.
2. Choose an Ubuntu Server LTS AMI and a small instance type appropriate for a learning demo.
3. Create/download a key pair and keep the private key safe.
4. Configure the EC2 security group:
   - SSH TCP 22: your own current public IP only.
   - HTTP TCP 80: `0.0.0.0/0` for a public demo website.
   - Do not open MySQL port 3306 to the internet.
5. Launch and connect using EC2 Instance Connect or SSH.

### C. Connect EC2 to RDS securely
1. Put EC2 and RDS in the same VPC (or configure appropriate VPC routing).
2. In the RDS security group inbound rules, add MySQL TCP 3306 with source set to the **EC2 security group ID**.
3. Keep RDS private (`Public access: No`).
4. Use the RDS endpoint as `DB_HOST` in the EC2 `.env`.
5. This allows database traffic from EC2 while blocking direct public internet access to MySQL.

### D. Install and run the app on EC2
Connect to the instance and run:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip mysql-client
sudo apt install -y nginx
```

Copy the `Hostel_Hub` project folder to EC2 (for example with `scp` from your computer), then:

```bash
cd Hostel_Hub
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
```

Set these values in `.env` using your real RDS details and strong unique passwords:

```env
FLASK_SECRET_KEY=use-a-long-random-secret-value
FLASK_DEBUG=0
DB_HOST=your-rds-endpoint
DB_PORT=3306
DB_USER=hostelapp
DB_PASSWORD=your-strong-db-password
DB_NAME=hostel_hub
ADMIN_USERNAME=hosteladmin
ADMIN_PASSWORD=your-strong-admin-password
```

Create the database and a limited application user. Connect with the RDS master account from EC2 (replace placeholders):

```bash
mysql -h YOUR_RDS_ENDPOINT -u YOUR_MASTER_USER -p
```

Then in the MySQL prompt:

```sql
CREATE DATABASE IF NOT EXISTS hostel_hub;
CREATE USER 'hostelapp'@'%' IDENTIFIED BY 'CHOOSE_A_LONG_UNIQUE_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE ON hostel_hub.* TO 'hostelapp'@'%';
FLUSH PRIVILEGES;
EXIT;
```

Import tables and sample records:

```bash
mysql -h YOUR_RDS_ENDPOINT -u hostelapp -p hostel_hub < schema.sql
```

Start the application for a quick test:

```bash
source venv/bin/activate
gunicorn --workers 2 --bind 127.0.0.1:8000 app:app
```

For a public website, configure Nginx as a reverse proxy to Gunicorn. Create `/etc/nginx/sites-available/hostel-hub`:

```nginx
server {
    listen 80;
    server_name YOUR_EC2_PUBLIC_IP_OR_DOMAIN;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Enable it:

```bash
sudo ln -s /etc/nginx/sites-available/hostel-hub /etc/nginx/sites-enabled/hostel-hub
sudo nginx -t
sudo systemctl restart nginx
```

Keep Gunicorn running using a systemd service for a persistent deployment. For a class demonstration, you can first test Gunicorn in the terminal. Add HTTPS with a domain and a TLS certificate before using real student information.

## 7. Open the website
Visit `http://YOUR_EC2_PUBLIC_IP/`. Sign in using the admin username and password configured in `.env`.

## 8. Important security notes
- Never upload `.env`, passwords, private keys or database credentials to GitHub.
- Change the Flask secret and admin password before deployment.
- Keep `FLASK_DEBUG=0` on EC2.
- Use a private RDS database and allow port 3306 only from the EC2 security group.
- Use HTTPS before handling real student data.
- This is an educational starter project. Before production use, add stronger validation, CSRF protection, role controls, backups, audit logs and secure service management.
- The sample complaint form verifies the student's register number but does not provide a student account. For a real hostel, add student authentication.

## 9. Troubleshooting
- `Access denied`: check DB_USER and DB_PASSWORD and database grants.
- `Can't connect to MySQL server`: check RDS status, endpoint, VPC, and security-group source rule.
- `Unknown database`: create `hostel_hub` and import `schema.sql`.
- `ModuleNotFoundError`: activate the virtual environment and run `pip install -r requirements.txt`.
- Admin login fails: check `ADMIN_USERNAME` and `ADMIN_PASSWORD` in `.env`; if the admin already exists, changing `.env` does not reset its existing password. Update its hash through a small admin-reset script or recreate the local demo database.

## 10. Expected screens
- Login: centered white login card on a pale grey background with blue login button.
- Dashboard: left blue-themed navigation sidebar and five statistic cards.
- Students: add-student form and searchable student table with Edit/Delete actions.
- Rooms: add-room, allocate, vacate forms and room availability table.
- Fees: fee entry form and paid/pending records table.
- Complaints: student complaint list with Pending/Resolved status controls.
- Student complaint form: public page where a student enters register number and complaint details.
