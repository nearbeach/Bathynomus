# AGENTS.md

Context for AI coding agents working on Bathynomus. Humans should start with [README.md](README.md) and the `docs/`.

## What Bathynomus is

An open source quality assurance tool, in the spirit of HP Quality Center / ALM. It is in alpha. Everything belongs to a
**product**: requirements, folders, test cases (with an unchangeable version history), test runs and their results,
reports on those runs, and bugs (which can be linked to the results where they were found).

## Stack

- **Backend:** Django 6.1, Django REST framework, django-vite. Python 3.12+. SQLite by default, PostgreSQL 15+ optional.
- **Frontend:** Vue 3 + TypeScript, vue-router, pinia, petite-vue-i18n, and the `whelk-ui` component library. Built with
  Vite into `Bathynomus/static/Bathynomus/` (ignored by git). Node 22, 24 or 26.
- `local/` is the Django project used for development and tests. `Bathynomus/` is the installable app.

## Commands

```bash
venv/bin/python manage.py test --parallel              # backend tests
venv/bin/python manage.py makemigrations --check --dry-run   # CI fails on missing migrations
npm run lint && npm run type-check && npm run test:unit -- --run
npm run build && venv/bin/python -m pytest e2e -n auto  # browser tests, need the build first
venv/bin/sphinx-build -W docs docs/_build               # docs, warnings are errors
```

- Settings read `.env` (see `.env.example`). Without one, pass `DJANGO_SECRET_KEY=anything` on the command line.
- The browser tests need `venv/bin/playwright install chromium`, or add `--browser-channel chrome` to use an installed
  Google Chrome.
- The tests for two users changing something at the same time are skipped on SQLite.

## Backend layout and rules

```
Bathynomus/
  models/        one folder per area; every model extends CommonInfo
  serializers/   DRF serializers, one file per area
  services/      <Area>Service classes: all the real work, and any permission check the url can not do
  views/api_v1/  thin ViewSets: a permission decorator, then one service call
  urls/api_v1.py the router. urls/base.py has a comment listing every url
  utils/         api helpers and enums (IntegerChoices)
  tests/         Django tests; base.BathynomusData builds two products with one of every object
```

- **CommonInfo** (`models/abstraction/common_abstractions.py`) gives every model `creation_user`, `change_user`, dates and
  `is_deleted`. Nothing is ever really deleted: set `is_deleted=True` with `.update(is_deleted=True, change_user=...,
  date_modified=timezone.now())`, and filter `is_deleted=False` everywhere, including on owners (e.g.
  `folder__is_deleted=False`).
- Domain objects use UUID primary keys. Access-control tables use BigAutoField.
- **Permissions.** A user's groups are assigned to products (`ObjectAssignment`); the `PermissionSet` they have in each
  group gives a level 0–4 per area (`utils/enums/permission_enum.py`). The highest level from a group with access to the
  product wins.
  - Urls look like `/api/v1/<destination>/<id>/<child_destination>/<child_id>/`. Use `@object_permission(level)` when
    the url has an id, `@destination_permission(level)` when it does not. Both pass `user_level` to the view.
  - A new destination must be added to **both** `utils/api/get_product_id.py` (how to reach its product) and
    `utils/api/object_to_permission_set_mapping.py` (which PermissionSet field decides access).
  - When the product comes from the body or query instead of the url, the service checks it with
    `utils/api/check_product_level.py`.
  - Single objects are returned with `user_level`, so the frontend knows what to offer.
- An object that does not exist, or belongs to another parent, is a 404. No access is a 403. Logged out is a 401.
  A clash with what is saved is a 409 (`utils/api/conflict.py`). Use `select_for_update()` inside `transaction.atomic()`
  where two users could change the same thing.
- **Api documentation** (drf-spectacular, at `/api/v1/docs/`). Describe every new endpoint with
  `@extend_schema_view(action=describe(...))` from `utils/api/schema.py`, not `extend_schema` - that one needs a setting
  the site does not have. Give it a summary, the request serializer and the answer. Answers that a service builds as a
  dict are described in `serializers/schema_serializer.py`; `tests/test_schema.py` checks them against real answers and
  fails on any drf-spectacular warning. The 400/401/403/404 answers are added for you.
- A new PermissionSet field needs a migration; decide what existing permission sets get (see `0002_requirement.py`).

## Frontend layout and rules

```
src/
  pages/        one component per route, plus <area>.spec.ts tests
  components/   shared pieces (ProductNav, TestCasePicker, RunSummary, ResultStatus, ...)
  composables/  api types and url helpers per area; api.ts has callApi and the permission levels
  locales/en.json  every text the user sees, as flat keys like "requirement_page.save"
  router/router.ts
  testing.ts    mountPage, mockApi, mockUrls for the unit tests
```

- `callApi` never throws; look at `status`. Pages follow the same pattern: 401 → `goToLogin()`, 403/404 → `NotFound`,
  anything else → an error with *Try again*.
- What a list shows (search, filters, page) lives in the url query, so links and the back button work.
- Accessibility matters: the browser tests run axe on pages at 1280px and 375px wide, and fail if the page scrolls
  sideways. Use real labels, `role="alert"` / `role="status"` for messages, and move the focus sensibly after actions.
- Colours always come with a symbol and a label (see `ResultStatus.vue`).

## Writing style

Comments, docs and interface text use short, plain sentences (written for non-native English readers). Comments say
*why*, not what. Docs are reStructuredText in `docs/`, and user-facing behaviour changes should update them.

## Housekeeping

- The version is in `pyproject.toml`, `package.json` and `package-lock.json`; raise all three together.
- Add tests at every level you touch: Django tests for the api, a `*.spec.ts` for pages, and an `e2e/` test for a new
  flow.
- Do not commit or push unless asked.
