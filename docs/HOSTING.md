# Running Locally & Hosting QuantLab

QuantLab is designed to be **local-first**, while staying straightforward to host on a home server, VPS, or private cloud.

---

## Option A: Run Locally (Recommended for Personal Use)

### Linux / macOS

```bash
git clone <your-repo-url>
cd quantlab
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: load sample data
flask --app run seed

# Start the server
python run.py
```

### Windows (PowerShell)

```powershell
git clone <your-repo-url>
cd quantlab
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Optional: load sample data
flask --app run seed

# Start the server
python run.py
```

Open **`http://127.0.0.1:5000`**.

### Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `SECRET_KEY` | dev key | **Change this in production** (random 32+ char string). |
| `DATABASE_URL` | `sqlite:///instance/quantlab.db` | Database URI (supports SQLite or PostgreSQL). |
| `HOST` | `0.0.0.0` | Bind address for `run.py`. |
| `PORT` | `5000` | Port for `run.py`. |
| `FLASK_DEBUG` | `1` | Set to `0` in production. |

### Resetting the Local Database After Schema Changes

If you upgrade between versions and SQLite reports a missing column (e.g., `no such column: ...`):

1. Stop the running server.
2. Back up `instance/quantlab.db` if you have data you want to keep.
3. Delete `instance/quantlab.db` and restart (or run `flask --app run seed` for demo data).

---

## Option B: Host with Gunicorn (VPS / Linux Server)

Do **not** use Flask's built-in development server in production. Use **Gunicorn**:

```bash
source .venv/bin/activate
pip install gunicorn

export SECRET_KEY="replace-with-a-long-random-secret"
export FLASK_DEBUG="0"

gunicorn -w 2 -b 0.0.0.0:8000 "run:app"
```

### Example `systemd` Service (`/etc/systemd/system/quantlab.service`)

```ini
[Unit]
Description=QuantLab Quantitative Research App
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/quantlab
Environment="SECRET_KEY=replace-with-a-long-random-secret"
Environment="FLASK_DEBUG=0"
ExecStart=/opt/quantlab/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 "run:app"
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now quantlab
```

### Example Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name quantlab.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Then enable HTTPS with Certbot:

```bash
sudo certbot --nginx -d quantlab.yourdomain.com
```

---

## Option C: Host with Docker

Create a `Dockerfile` in the repository root:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .
RUN mkdir -p instance

ENV FLASK_DEBUG=0
EXPOSE 8000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8000", "run:app"]
```

Build and run with a persistent volume for `instance/quantlab.db`:

```bash
docker build -t quantlab .
docker run -d \
  -p 8000:8000 \
  -e SECRET_KEY="replace-with-a-long-random-secret" \
  -v quantlab_data:/app/instance \
  --name quantlab \
  quantlab
```

---

## Security Reminder for Public Hosting

QuantLab v0.3.0 is built as a **single-user research tool without login authentication** (`FR-13` is planned for a future version). If you host it on a public server:
- Put it behind **HTTP Basic Auth** in Nginx, a **VPN** (e.g., Tailscale / WireGuard), or **Cloudflare Access**.
- Regularly download backups from **Settings & Data → Download SQLite Backup (.db)**.
