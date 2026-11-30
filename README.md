# SakhiMart

AI-assisted, cybersecure community commerce and savings-record prototype for Self-Help Groups (SHGs).

## Technology

- **Backend:** Python 3.13, Flask
- **Database:** SQLite
- **Frontend:** HTML, Jinja2 templates, CSS
- **Security:** Werkzeug password hashing, parameterized SQLite queries, session-based authentication, input validation
- **AI/data modules:** Pandas-based business analytics, Matplotlib charts, OpenCV image-quality checks (optional)

## Project structure

```text
SakhiMart/
├── app.py
├── schema.sql
├── requirements.txt
├── templates/          # Flask pages
├── static/             # CSS and static assets
├── instance/           # Local SQLite database (created automatically)
├── backend/            # Shared database helper
├── security/           # Authentication, access-control, ledger and fraud demos
├── ai/
│   ├── business_advisor/
│   ├── feedback_monitor/
│   ├── product_intelligence/
│   └── voice_assistant/
├── data/               # Fictional demonstration datasets
├── tests/
└── documentation/
```

## Run on Windows (PowerShell)

Open PowerShell in the repository root:

```powershell
py --version
py -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000.

Keep the PowerShell window open while using the application. Stop the server with Ctrl+C.

## Demo login

- Phone: `9000000000`
- Password: `sakhi123`

This is a local demonstration account only. Change or disable demo credentials before any public deployment.

## Main pages

- `/` — home and product overview
- `/register` — create a seller account using name, 10-digit phone number and password
- `/login` — sign in using phone number and password
- `/products` — browse and add products
- `/transactions` — record deposits and withdrawals and view the current calculated balance
- `/advisor/` — business analytics dashboard using the included fictional CSV data
- `/health` — basic application/database health check

## Tests

Install requirements, then run:

```powershell
.\venv\Scripts\python.exe -m pytest -v
```

The test suite covers application routes, registration/login, product creation, savings transactions, withdrawal validation, the security modules and business-advisor calculations.

## Optional OpenCV image checks

The image-quality script needs OpenCV. Install it separately:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-vision.txt
```

Then run:

```powershell
.\venv\Scripts\python.exe ai/product_intelligence/image_validation.py --image sample_product.jpg
```

## Security and prototype limitations

- Set a strong random `SAKHIMART_SECRET` environment variable before deployment.
- The included demo credentials and development configuration are not production credentials.
- Add CSRF protection, persistent rate limiting/account lockout, HTTPS, secure deployment configuration and security review before exposing the app publicly.
- The standalone role-based access, hash-chain ledger, fraud-monitoring and audit-logging scripts demonstrate security concepts; they are not all wired into the Flask workflows.
- The business advisor currently uses fictional sample sales data. Its database query is a placeholder until a full orders/order-items schema exists.
- This prototype records savings transactions; it does not move money or connect to UPI/banking services.
