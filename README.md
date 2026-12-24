# Beauty Retail Management System

A database-driven web application for managing a beauty retail store. It combines a Python/Flask backend, a MySQL relational database and a Romanian-language web interface built with HTML, CSS and Jinja templates.

Designed as an academic portfolio project, it demonstrates relational database design, SQL queries, web forms and inventory management.

## Features

- Product catalog with brands, categories, prices and stock levels.
- Administration dashboard with average product prices, above-average-priced products and total inventory value.
- Create, read, update and delete products, categories, brands and customers.
- Create orders, manage order items, calculate line totals and retain the price at the time of purchase.
- Update inventory automatically when products are added to or removed from orders.
- Customer reviews linked to products actually purchased, with rating statistics.
- Recent reviews and premium products displayed on the homepage.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Backend | Python 3.11+ and Flask |
| Database | MySQL 8+ / MariaDB 11.8 (tested), PyMySQL |
| Frontend | HTML, CSS, Jinja2, Font Awesome |
| Configuration | Environment variables and python-dotenv |

## Database design

The schema includes seven related tables:

```mermaid
erDiagram
    BRANDS ||--o{ PRODUCTS : supplies
    CATEGORIES ||--o{ PRODUCTS : classifies
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : appears_in
    CUSTOMERS ||--o{ REVIEWS : writes
    PRODUCTS ||--o{ REVIEWS : receives
    ORDERS ||--o{ REVIEWS : verifies
```

- **Primary and foreign keys** define relationships.
- **Order items** use a composite primary key (order ID, product ID).
- **SQL JOINs, aggregate queries, subqueries and constraints** support catalog views, statistics and data integrity.
- **Parameterized queries** handle form inputs; stock changes and order-line changes are committed together.

## Getting started

### 1. Prerequisites

Install [Python](https://www.python.org/downloads/) (3.11 or later) and [MySQL Community Server](https://dev.mysql.com/downloads/mysql/) (8 or later). Start the MySQL service.

Download the repository or clone it:

```bash
git clone https://github.com/popescuioana803-glitch/beauty-retail.git
cd beauty-retail
```

### 2. Install Python dependencies

On Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

### 3. Configure MySQL

Open the new `.env` file in a text editor. Update `DB_USER` and `DB_PASSWORD` with your own local MySQL credentials. The example uses the database name `beauty_retail` and port `3306`. The user must be allowed to create the database and its tables, or the database may be created and the needed privileges granted beforehand by a local administrator.

For a stable Flask session across restarts, set `FLASK_SECRET_KEY` to a random secret. Never commit your `.env` file to GitHub.

Initialize the database and insert fictitious sample data (only when all tables are empty):

```powershell
.\.venv\Scripts\python.exe db.py
```

On macOS/Linux, use `.venv/bin/python db.py` instead.

### 4. Run the application

```powershell
.\.venv\Scripts\python.exe app.py
```

On macOS/Linux, use `.venv/bin/python app.py` instead.

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Open the dashboard to access the administration pages.

## Project structure

```text
beauty-retail/
├── app.py              # Flask routes and application logic
├── db.py               # MySQL connection, schema initialization, sample data
├── schema_mysql.sql    # Tables, keys and constraints
├── templates/          # Jinja2 HTML pages and forms
├── static/css/         # Styling
├── tests/test_app.py    # Automated tests
├── requirements.txt    # Python dependencies
├── .env.example        # Local configuration template (no passwords)
└── .gitignore
```

## Verification

Run the automated tests from the project directory:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The default suite uses a temporary SQLite database as a test double for MySQL, with the original SQL operations adapted for SQLite. It tests schema initialization, page rendering, product/brand/category/customer CRUD, order pricing, inventory updates, duplicate-field handling and review validation. All four test cases pass both with the temporary SQLite test database and with a real MariaDB 11.8.9 server (MySQL-compatible). Oracle MySQL itself was not tested. The Flask server was also started with the real database and returned HTTP 200 for the homepage, dashboard, product catalog, orders, reviews and stylesheet.

For testing against a real MySQL server, use an isolated disposable test server, set `BEAUTY_TEST_MYSQL=1` and `DB_NAME=beauty_retail_test` in the environment, and run the same test command. The database must not already exist. The suite creates it, seeds it and drops it when the run finishes. Do not use a production server or a database containing real records.

## Scope

This is a local educational demo, not a production e-commerce platform. It does not include user authentication, payment processing, or production-grade CSRF protection. Do not expose the Flask development server to the public internet or enter real customer information.
