# Point of Sale (POS)

A web-based Point of Sale application built with Django. The project provides a foundation for managing a product catalogue and recording retail transactions through a browser-based checkout workflow.

> **Project status:** Existing application under active modernization. This repository contains an earlier Django implementation; production deployment and security hardening are not yet complete.

## Current functionality

- User authentication using Django's authentication system
- Dashboard showing product and category counts, daily transaction count, and daily sales
- Product category management
- Product catalogue management
- Checkout workflow with item quantities, subtotal, and tax display
- Sales transaction history
- Receipt view with a print action

## Technology

- Python
- Django
- Django templates
- JavaScript and jQuery
- SQLite for local development

The current codebase includes a legacy dependency set in `posApp/requirements.txt`. Dependency upgrades and a production database configuration are part of the modernization work.

## Getting started

1. Clone the repository:

   ```bash
   git clone https://github.com/RonaldKiprotich/POS.git
   cd POS
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   On Windows:

   ```powershell
   .venv\\Scripts\\Activate.ps1
   ```

   On macOS or Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install the current project dependencies:

   ```bash
   pip install -r posApp/requirements.txt
   ```

4. Apply migrations and create an administrator account:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. Start the development server:

   ```bash
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000/ in your browser.

## Modernization priorities

The next engineering phase will focus on:

- Moving secrets and environment-specific settings out of source code
- Upgrading Django and pinning supported dependencies
- Removing committed virtual-environment files and local database artifacts from version control
- Using decimal arithmetic and database transactions for reliable checkout calculations
- Validating quantities, prices, tax, and payment values on the server
- Correcting and testing receipt generation
- Adding automated tests for authentication, catalogue management, checkout, and sales
- Improving deployment configuration, documentation, and screenshots

## Security and data

Do not use real customer, employee, or payment information in development or demo environments. Configure a new secret key and production settings through environment variables before deployment. The checked-in database and virtual-environment artifacts are legacy repository contents and should not be used as deployment assets.

## License

No license has been specified yet.