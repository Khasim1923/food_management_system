"""Prepare a new Neon-backed development project on this computer."""

import getpass
import os
from pathlib import Path
import secrets
import subprocess
import sys
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def run(*args):
    subprocess.run([sys.executable, *args], check=True)


def configure():
    file = ROOT / ".env"
    if file.exists():
        print("Keeping existing .env. Check its database before running migrations.")
        return
    print("Use a new, empty Neon database dedicated to Smart Food Management System.")
    url = getpass.getpass(
        "Paste your Neon PostgreSQL URL (hidden), then press Enter: "
    ).strip()
    parsed = urlsplit(url)
    if not (
        parsed.scheme in ("postgres", "postgresql")
        and parsed.hostname
        and parsed.hostname.endswith(".neon.tech")
        and parsed.password
        and parsed.path.strip("/")
        and parse_qs(parsed.query).get("sslmode", [""])[0]
        in ("require", "verify-full", "verify-ca")
        and not any(c.isspace() for c in url)
    ):
        raise SystemExit(
            "Expected the complete Neon URL including sslmode=require. Paste the URL alone without quotes or psql."
        )
    demo = (
        input("Use simulated demo data (strict booking deadlines)? [y/N] ").strip().lower()
        == "y"
    )
    with file.open("x", encoding="utf-8") as f:
        f.write(
            f"SECRET_KEY={secrets.token_hex(48)}\nDATABASE_URL={url}\nDEBUG=1\nDEMO_MODE={int(demo)}\nALLOWED_HOSTS=localhost,127.0.0.1\n"
        )
    print("Saved your private .env in the project folder. Do not share it.")


def main():
    configure()
    import django

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    from django.conf import settings
    from django.db import connection
    from apps.accounts.models import User

    if "mess_user" in connection.introspection.table_names():
        raise SystemExit(
            "This is the previous single-app database. No migration has been run. "
            "Follow the single-app upgrade section in README.md before starting the six-app version."
        )

    if (
        input("Apply the Smart Food Management System tables to this project's database? [y/N] ")
        .strip()
        .lower()
        != "y"
    ):
        raise SystemExit("No tables changed. Run setup again when ready.")
    run("manage.py", "migrate")
    if settings.DEMO_MODE and not User.objects.exists():
        run("manage.py", "seed_demo")
    if not User.objects.filter(is_superuser=True).exists():
        print(
            "Choose an administrator username and a separate strong password. Email can be blank."
        )
        run("manage.py", "createsuperuser")
    run("manage.py", "check")
    print("Setup finished. Open http://127.0.0.1:8000/ once the server starts.")


if __name__ == "__main__":
    main()
