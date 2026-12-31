# Bathynomus

Bathynomus is currently in alpha development. Currently it is only a prototype, however we are hoping to have a minimum
viable product in early 2027.

## What is Bathynomus?

Bathynomus is an open source quality assurance tool.

## Features

The main planned features for Bathynomus are;

* Create products
* Create requirements
* Create test cases
* Create test plans
* Create test runs
* Create reports from test runs
* Create issues/bugs

We are currently under active development and are hoping to have a minimum viable product in early 2027.

## Development

You need Python 3.12 or newer, and Node 22, 24 or 26.

```bash
python3 -m venv venv
venv/bin/pip install -r requirements-dev.txt
npm install
venv/bin/python manage.py migrate
venv/bin/python manage.py createsuperuser
```

Run these two next to each other, then open http://localhost:8000

```bash
npm run dev
venv/bin/python manage.py runserver
```

New users can not see anything yet. In the administration pages, create a group and a permission set, connect them to
the user with a user group, and give the group access to products with an object assignment. Users who can add products
can also create their own.

### Tests

```bash
venv/bin/python manage.py test --parallel
npm run test:unit -- --run
npm run build && venv/bin/python -m pytest e2e -n auto
```

The browser tests need `venv/bin/playwright install chromium` once.
