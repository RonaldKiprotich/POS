# Retail Point of Sale System

A Django-based retail Point of Sale (POS) application for maintaining a product catalogue, recording checkout transactions, and issuing printable receipts.

The repository is being modernized from an earlier Django implementation. The checkout workflow now recalculates all monetary values on the server, uses decimal database fields, and preserves products referenced by historical sales.

## Features

- Authenticated staff access
- Dashboard with daily transaction and sales summaries
- Product category management
- Product catalogue management with active and archived states
- Browser-based checkout with quantities and configurable tax
- Server-side price and total calculation
- Payment validation and change calculation
- Transaction history and printable receipts
- SQLite for local development and PostgreSQL configuration for deployment
- Automated Django checks and tests through GitHub Actions

## Technology

- Python 3.10+
- Django 5.2
- Django templates, JavaScript and jQuery
- SQLite / PostgreSQL
- WhiteNoise for static-file serving
- GitHub Actions for continuous integration

## Local setup

1. Clone the repository and enter the project directory:

   ```bash
   git clone https://github.com/RonaldKiprotich/POS.git
   cd POS
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Windows PowerShell:

   ```powershell
   .venv\\Scripts\\Activate.ps1
   ```

   macOS / Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Configure local environment variables. The application defaults to local development settings. For a custom local secret, set `DJANGO_SECRET_KEY`. For example, generate one with:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

   Set `DJANGO_SECRET_KEY` to the generated value in your shell or environment manager. Do not commit real secrets.

5. Apply database migrations and create a staff administrator:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. Start the development server:

   ```bash
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000/ and sign in with the staff account you created.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django signing secret | Local-only fallback |
| `DJANGO_DEBUG` | Enable debug mode | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | `127.0.0.1,localhost` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins | Empty |
| `DJANGO_TIME_ZONE` | Application time zone | `UTC` |
| `DB_ENGINE` | Database backend | SQLite |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection settings | Local defaults |
| `DJANGO_SECURE_SSL_REDIRECT` | Redirect HTTP to HTTPS | `False` |

For production, set `DJANGO_DEBUG=False`, provide a unique secret, configure allowed hosts and CSRF origins, use PostgreSQL, enable HTTPS, and set secure deployment environment variables.

## Tests and quality checks

Run the automated test suite:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

GitHub Actions runs these checks on pushes and pull requests to `master`.

## Checkout integrity

The server uses current database product prices rather than trusting prices or totals submitted by the browser. It validates quantities, tax, and tendered payment, calculates subtotal, tax, grand total, and change using decimal arithmetic, and saves the sale and its line items in one database transaction.

Products linked to completed sales are archived rather than deleted so historical receipts remain available.

## Security and demo data

Do not store real customer, employee, or payment information in a demo environment. The repository contains a legacy SQLite database from the original project; back it up and replace it with a clean database before any public demo or production deployment. The old exposed Django secret must not be reused.

## License

No license has been specified yet.
