# SmartFood Campus — Smart Food Management System

A complete, multi-page Django web application for one hostel. The project uses the dark teal SmartFood Campus visual design, a separate Django backend, and your own Neon PostgreSQL database. It follows the six-app structure from the earlier Smart Food Management System project.

No React, REST API, or external AI API is required. QR scanning is intentionally replaced with a digital pass code and manual college-ID verification. No actual student records or database credentials have been copied from the reference website.

## Update 2 — Use the existing Neon database

**Already running the previous six-app project?** Back up the project folder and your Neon database before updating. Stop the development server. Extract this new ZIP over the existing project or copy its source files into the existing folder. Keep your private `.env` and `.venv` unchanged; the ZIP does not contain either. Use the same database URL. Do not run seed_demo again.

```powershell
.\.venv\Scripts\activate
python manage.py check
python manage.py migrate
python manage.py runserver
```

The additive migrations add student contacts and an SMS reminder log, and synchronize the old schedule fields; existing bookings, attendance, users and menus are retained. The update does not create a new database. Staff passwords are unchanged.

### Strict daily booking

Booking starts at midnight IST on the meal date and closes exactly two hours before the serving start, at an exclusive cutoff. Existing default serving times are breakfast 7 AM, lunch noon, dinner 7 PM:

| Meal | Booking opens | Cutoff | Reminder begins |
|---|---|---|---|
| Breakfast | 12:00 AM | 5:00 AM | 4:30 AM |
| Lunch | 12:00 AM | 10:00 AM | 9:30 AM |
| Dinner | 12:00 AM | 5:00 PM | 4:30 PM |

If serving timings are changed, deadlines are derived from the new serving time, not from hard-coded defaults. Tomorrow's menu can be viewed but is not yet bookable. The booking action disappears when the cutoff is reached and the transactional backend rejects late POST requests, including those from old tabs. Demo mode cannot bypass this rule. No menu means no booking; publish the menu before midnight. Students who already booked or marked skip are not sent a reminder.

### Add contact numbers

Sign in at http://127.0.0.1:8000/hostel-admin/login/ with your superuser username and password. Choose Manage Accounts, select a student, and look under Smart Food Management System:

- Contact number: exactly 10 digits, stored as text without a country prefix.
- SMS reminders enabled: tick this only for students who consented to receiving reminders.
- Save.

The fields are `accounts_user.contact_number` and `accounts_user.sms_reminders_enabled`. You can add them in Neon directly after running migrations, but the admin form is safer because it validates the number. There is no need to create a separate contacts table.

### SMS reminders

Without a worker, the booking page still shows an in-app alert during the last 30 minutes for a student who has not decided. For automatic SMS and audit logs, keep the reminder worker running (separate terminal, use the same private .env):

```powershell
python manage.py send_meal_reminders --watch
```

Or double-click `Start-Meal-Reminder-Worker.bat`. It checks the current time every 30 seconds. Run it 24/7 as a background worker in production. It will start processing when the 30-minute reminder window begins, or later within that window if the worker was offline, and will never submit a new SMS after the cutoff. Once claimed, a reminder is logged uniquely per student and meal. The system records whether it was in-app only, demo logged, accepted by the gateway, rejected, or outcome unknown. Unknown outcomes are not retried automatically to avoid double-sending. An accepted API request is not proof of handset delivery.

Safe preview (read-only, no outgoing SMS and no audit records):

```powershell
python manage.py send_meal_reminders --preview
python manage.py send_meal_reminders --preview --at "2026-12-19 16:30"
```

Use the relevant date and time on your demo database, 30 minutes before that meal's cutoff. For an immediate actual-due check, omit --watch. In `SMS_MODE=console` (the default), due SMS-enabled numbers are locally logged with the number masked and no external messages are transmitted.

### Enable live SMS (Fast2SMS India DLT)

The configurable implementation uses the official Fast2SMS DLT Single POST API. It accepts 10-digit mobile numbers. Obtain a real Fast2SMS account, API credentials, an approved sender ID and message ID, and a DLT-approved template with two variables in this order: meal name (Breakfast/Lunch/Dinner) and booking deadline. Suggested template to submit for approval:

`SmartFood: {#var#} booking closes at {#var#}. Open the student portal to book or skip your meal.`

Use the actual approved template/IDs rather than the suggested text if your provider requires changes. Provider documentation: https://docs.fast2sms.com/reference/dlt-sms-single

Add these to your private existing .env (never share the API key):
```text
SMS_MODE=fast2sms
FAST2SMS_API_KEY=YOUR_API_KEY
FAST2SMS_SENDER_ID=APPROVED_HEADER
FAST2SMS_MESSAGE_ID=APPROVED_NUMERIC_MESSAGE_ID
```

Restart the reminder worker. Only eligible active students with valid stored contact numbers and SMS reminders enabled receive live requests. Ensure the numbers are consented, the provider account is funded, and an appropriate approved template is configured. SMS delivery costs and operator delivery are external to Django. Test with your own consented number before enabling the entire student roster. No real SMS was sent or tested during development. Set `SMS_MODE=off` for in-app-only reminders.

### Monthly consumption history

Students open Meal History at `/consumption/`. Their own summary shows total, breakfast, lunch, dinner and each verified service record. The current month includes only the first of that month through today's date, with service timestamp no later than the current time. Previous months include the full selected month. Booked/denied/cancelled/uncollected meals do not count. The admin dashboard provides the same verified totals by student.

### Admin login and CRUD

- Click Admin Login → enter the superuser credentials you created during setup.
- Admin Dashboard → Manage Accounts → Add account or open an existing user to edit contact information, user role, active status, etc.
- The protected standard Django Administration is available at `/admin/`, also reachable from the dashboard.
- Delete a student/account only if it has no operational history and isn't an administrator. Otherwise deactivate it (uncheck Active). This preserves meal and feedback history. Unlinked unused meal records can also be removed in Django admin. Meals with bookings, stock, or reminders remain protected.
- The kitchen portal remains separate; ordinary kitchen staff cannot access the admin-only dashboard or contact numbers.
- If you forgot the superuser username, inspect Users from the Neon table or use `python manage.py shell` with `get_user_model()`. Reset the password with `python manage.py changepassword hosteladmin` (replace with your actual username).

### Verification on your laptop

The test settings create an in-memory database solely for the automated tests; they never touch your Neon database or send live SMS. Normal website usage continues to require Neon PostgreSQL.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.bookings --settings=config.test_settings
```

The included tests cover deadline enforcement, monthly verified counts, reminder deduplication, and admin role isolation. The development environment could not install Django, so the supplied Django runtime tests must be run on your laptop.

---

## 1. Run the project on Windows

Extract the ZIP. Open the extracted **SmartFood-Campus-Django** folder in VS Code (the folder that contains `manage.py`).

### Option A — easiest setup

1. Install or select Python 3.13.
2. Create a **new empty Neon PostgreSQL database** for this project.
3. Copy the Neon PostgreSQL connection URL, including its SSL parameters.
4. Run:

```powershell
.\Start-Smart-Food-Management-System.bat
```

The launcher creates a virtual environment, installs the packages, asks for your Neon URL privately, applies migrations, optionally inserts fictional demo data, and starts the server.

At the prompts:
- Select simulated demo data (**y**) if you want an immediately populated dashboard for a hackathon. Booking deadlines remain strict in demo mode; only serving and feedback windows remain relaxed for today's meals.
- Confirm migrations.
- Choose a demo password of at least 12 characters. This password is used only by the newly generated demo students and kitchen staff.
- Create a separate superuser such as `hosteladmin`, with a different password.

On subsequent runs, launch the BAT again. Do not share the private .env file or demo passwords.

### Option B — commands (recommended for learning Django)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python setup_local.py
python manage.py runserver
```

For Command Prompt use `.venv\Scripts\activate.bat` instead of Activate.ps1.

Open **http://127.0.0.1:8000/**. Keep the terminal running.

### Manual database configuration

If you prefer to configure it yourself, copy `.env.example` to `.env`. Generate your own secret with:

```powershell
python -c "import secrets; print(secrets.token_hex(48))"
```

Put the generated value into SECRET_KEY and your own complete PostgreSQL URL into DATABASE_URL. Use DEBUG=1 for local development. Set DEMO_MODE=1 only in a dedicated demo database.

```powershell
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Skip seed_demo for a real residential database. The seed command deliberately refuses to run against an existing populated database. The real database is always PostgreSQL, not SQLite.

## 2. Portals and URLs

| Page | URL | Access |
|---|---|---|
| Homepage, public live aggregate metrics | / | Public |
| Student sign-in | /student_login/ | Public |
| Kitchen staff sign-in | /kitchen_login/ | Public |
| Hostel administrator sign-in | /hostel-admin/login/ | Public |
| Hostel administrator dashboard | /hostel-admin/ | Superuser |
| Role-based dashboard | /dashboard/ | Logged in |
| Weekly menus and student pre-booking | /food/ | Student login (staff see menu management) |
| Student survey and staff feedback overview | /food_survey/ | Logged in |
| Booking history / digital meal passes | /bookings/ | Student |
| Monthly actual meal consumption | /consumption/ | Student |
| Menu manager and editing | /menu/ | Logged in; edits staff-only |
| Kitchen prep overview | /prep/ | Kitchen staff |
| Ingredient calculation and plan history | /plan/ | Kitchen staff |
| Manual pass verification and serving | /serve/ | Kitchen staff |
| Ingredient stock and movements | /stock/ | Kitchen staff |
| Food waste and surplus distribution | /waste/ | Kitchen staff |
| Waste analytics and reporting | /reports/ | Kitchen staff |
| Student roster (read-only for kitchen) | /roster/ | Kitchen staff |
| Account management | /people/ | Superuser |
| Django administration | /admin/ | Superuser |
| Change password | /password/ | Logged in |

Every link loads a separate rendered Django page (MPA). The public homepage doesn't force login. Booking/survey pages do.

## 3. Demo workflow

After running `seed_demo`, open two separate browser sessions or regular/private windows.

- Student: **Y24CM133** (or another fictional demo registration number in the range Y24CM133–Y24CM198).
- Kitchen staff: **kitchen**
- Password: the password **you** set during seeding.
- Administrator: the username and password **you** chose via createsuperuser.

Demo accounts intentionally do not use the publicly displayed passwords from the reference site.

1. Sign in as student and book a meal before its two-hour deadline. Try changing to Skip, then booking again. Each meal allows three real choice changes. Non-Veg can be booked on Wednesday and Sunday only when published.
2. Your booking shows a digital pass code such as SF-000123. The kitchen can look up the code or registration number. Passes are identifiers, not authentication secrets; staff must verify college ID.
3. Sign in as kitchen staff. Refresh Overview to see the booking counts. Open Prep Calculator for head counts and ingredient quantities.
4. In Meal Verification, find the student and mark the meal served once.
5. Sign in as student and submit ratings for taste, hygiene, portion size and an optional comment. Feedback is accepted once per served meal, during the feedback window.
6. Kitchen staff can weigh cooked, served, reusable and plate food, close the meal, and view waste. Record safely assessed surplus portions and actual verified distribution in the surplus form. A surplus alert appears for >=10 portions with portions remaining; this is a coordination reminder, not a food-safety determination.
7. Open Reports or use the four CSV export buttons. The separate admin portal includes management controls and monthly attendance breakdowns. Delete only unused records; deactivate accounts with operational history.

The seed command creates fictional historical records, menus, students and test ingredient quantities. All numbers change based on database records and the date. Real deployments require genuine data and operating policies.

## 4. Django project structure

```text
SmartFood-Campus-Django/
├── config/
│   ├── settings.py      # installed apps, templates, database, timezone
│   ├── urls.py          # project URL routing using include()
│   ├── asgi.py
│   └── wsgi.py
├── apps/
│   ├── accounts/        # custom User, authentication, permissions, roster
│   ├── meals/           # day, meal and booking/serving schedule
│   ├── bookings/        # meal decisions and attendance
│   ├── feedback/        # survey and ratings
│   ├── inventory/       # ingredients, calculations, predictions and stock
│   └── dashboard/       # public home, staff charts, waste, reports
├── templates/
│   ├── base.html        # common header, footer and layout
│   ├── accounts/
│   ├── meals/
│   ├── bookings/
│   ├── feedback/
│   ├── inventory/
│   └── dashboard/
├── static/
│   ├── css/             # Bootstrap, base styling, campus.css theme
│   ├── js/              # interactions and local canvas charts
│   └── images/
├── ml/                  # optional simple simulated-data model
├── .env.example
├── requirements.txt
├── requirements-ml.txt
├── setup_local.py
└── manage.py
```

Each app owns its models, URLs, function-based views, forms, admin registration and migrations. The service modules hold transactional business rules, so views can stay readable. Templates live in one shared directory, arranged by feature.

## 5. Concepts you have learned, applied in this project

| Django concept | Where to see it |
|---|---|
| Project vs app | config/ and apps/ |
| URL routing / include | config/urls.py and each app's urls.py |
| Function-based views | apps/accounts/views.py, apps/meals/views.py, etc. |
| Template inheritance | base.html, then extends and block body in child pages |
| Templates and context dictionaries | dashboard/views.py, dashboard/landing.html |
| Static files | static/css/campus.css, static/js/campus.js |
| Model and fields | apps/meals/models.py |
| ForeignKey and OneToOneField | apps/bookings/models.py, apps/feedback/models.py |
| ModelForm / forms.Form | apps/feedback/forms.py, apps/bookings/forms.py |
| ORM create/filter/aggregate/annotate | apps/dashboard/views.py, apps/meals/services.py |
| Authentication and sessions | apps/accounts/views.py |
| Role checks and decorators | apps/accounts/permissions.py |
| CSRF token, POST, redirect | booking forms and booking view |
| Admin and custom UserAdmin | apps/accounts/admin.py |
| Migrations | the migrations/ directory of each app |
| Database transactions | booking and serving services |
| Context processor | apps/dashboard/ui.py |
| Environment configuration | config/settings.py and .env.example |

Example: when a student selects Book meal, a POST form with a CSRF token goes to the app URL, which calls the booking function-based view. It validates the form, then a transactional service checks the time window and role, creates or updates Booking with the Django ORM, and redirects to the page. The next GET request reads fresh PostgreSQL data and renders it via templates.

```text
Browser → urls.py → views.py → forms/service → models/ORM → Neon PostgreSQL
Browser ← template ← render(context)
```

## 6. Database relationships

- User → Booking (1-to-many).
- Schedule → Meal (1-to-many); unique date and meal slot.
- Meal → Booking (1-to-many); one student choice per meal.
- Booking → Attendance (1-to-0/1); one serving.
- Attendance → Feedback (1-to-0/1); one survey.
- Meal → Waste (1-to-0/1); one set of closed weights, with a later surplus-distribution update.
- Meal → Portion → Ingredient (ingredient recipe and stock).
- Meal → Prediction (multiple saved prep estimates).
- Ingredient → Movement (stock purchase/usage audit trail).

## 7. Demand calculations and AI

- The working prep calculator is a transparent rule: confirmed meal bookings plus a rounded-up 3% safety buffer, capped at the active student count.
- The optional historical estimate is a simple linear regression trained only on synthetic sample data. It is not validated for actual hostel demand. Install it only if you want to study how saved models integrate into Django:

```powershell
python -m pip install -r requirements-ml.txt
python -m ml.train
```

Restart Django after training. The backend gracefully falls back to booking count if the model or optional packages are unavailable. The model is not required for the demo.

Survey sentiment is a transparent rating-based label (4–5 Positive, 3 Neutral, 1–2 Negative), not a trained NLP classifier. The graphs use locally rendered canvas and the actual database aggregate values.

## 8. Admin and security

Open /hostel-admin/login/ and sign in with your existing Django superuser. Create accounts under the Admin Dashboard, /admin/ or People. Kitchen role grants kitchen-module access but not Django administration. Admins use a Django superuser; preserve history by deactivating accounts instead of deleting them. The student's password is never stored in plaintext (Django password hashing).

Keep `.env` private. No secret key, database URL or actual credentials are included in this ZIP. Do not use shared demo credentials or DEMO_MODE on a real hostel database. Use a distinct real database.

For local development set DEBUG=1. For a deployed site use DEBUG=0, your exact ALLOWED_HOSTS and HTTPS CSRF_TRUSTED_ORIGINS (example: https://your-real-domain.example). Set TRUST_PROXY_HTTPS=1 only if your trusted TLS-terminating proxy sets X-Forwarded-Proto correctly and untrusted requests cannot forge it. Run `python manage.py collectstatic --noinput` before production deployment. The launcher runs Django's development server, not a production server.

## 9. Verification checklist

This ZIP was statically checked for Python and JavaScript syntax, migration references and template/URL consistency. The authoring environment could not download Python dependencies, so it has **not** been runtime-tested against Django/Neon here.

After installing dependencies and configuring your own database, run:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py runserver
```

Then follow the demo workflow above. Connection errors usually indicate a missing or incorrect DATABASE_URL, SSL parameters or network access. An empty homepage before seeding is normal. The public and kitchen pages match the observed reference styling; additional protected student screens and module pages use the shared theme and the earlier Django workflows. The generated pages are not asserted to be a pixel-identical reproduction of every reference screen.
