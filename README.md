# Car Troubleshooting Assistant

Khmer-language expert system that diagnoses car problems from observed symptoms.
Flask + MongoDB, sign-in handled by Clerk.

## Layout

```
app/
  __init__.py          application factory
  config.py            settings from .env
  extensions.py        Mongo client, Clerk client
  auth/                Clerk session check, current_user, role decorators
  db/                  Mongo connection + repositories (all queries live here)
  engine/inference.py  pure expert-system logic (unit-tested)
  services/            audit log, taxonomy helpers
  routes/              one blueprint per feature
  templates/           one folder per feature (+ base.html)
  static/
data/seed/             starting facts, rules, taxonomy (JSON)
scripts/               seed_db, migrate_mysql_to_mongo, restructure_templates
tests/
run.py
```

## Setup (Windows PowerShell)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # then fill in the values
python -m scripts.seed_db     # first time only: loads data/seed/*.json
python run.py
```

Clerk: create an application at dashboard.clerk.com, copy the publishable and secret keys
into `.env`, and set `ADMIN_EMAILS` to your own email. Sign up with that email and you are admin.

## Roles

`admin` (everything) / `expert` (edit facts, rules, taxonomy) / `user` (use inference, own history).
Roles are stored in the `users` collection; identity and passwords are in Clerk.
Admins can pre-register an email with a role from the admin page.

## Tests

```powershell
python -m unittest discover -s tests -t . -v
```
