# Bathynomus

Bathynomus is currently in alpha development. Currently it is only a prototype, however we are hoping to have a minimum
viable product in early 2027.

## What is Bathynomus?

Bathynomus is an open source quality assurance tool.

## Features

The main features for Bathynomus are;

* Create products
* Create product requirements, and see how the test cases that cover them went
* Create test cases, with a history of every change
* Create test runs, and record the results
* Create reports from test runs
* Report bugs, from a failed result or on their own, and follow them until they are fixed
* Use everything from other programs, through an API with Swagger documentation

Planned for after the minimum viable product;

* Create test plans
* Assign the tests in a test run to testers, with more than one tester on a test to try and replicate a result

## Installation

See [Installation](docs/installation.rst) and [First time setup](docs/first-time-setup.rst) in the documentation.

## Development

You need Python 3.12 or newer, and Node 22, 24 or 26.

```bash
python3 -m venv venv
venv/bin/pip install -r requirements-dev.txt
npm install
cp .env.example .env
```

Fill in `DJANGO_SECRET_KEY` in `.env`. The file says how to create one. Then create the database;

```bash
venv/bin/python manage.py migrate
venv/bin/python manage.py createsuperuser
```

Run these two next to each other, then open http://localhost:8000

```bash
npm run dev
venv/bin/python manage.py runserver
```

New users can not see anything yet, see [First time setup](docs/first-time-setup.rst).

### Tests

```bash
venv/bin/python manage.py test --parallel
npm run test:unit -- --run
npm run build && venv/bin/python -m pytest e2e -n auto
```

The browser tests need `venv/bin/playwright install chromium` once.

The tests for users who change something at the same time are skipped on SQLite. To run them, fill in the `POSTGRES_`
settings in `.env` and use PostgreSQL 15 or newer.
