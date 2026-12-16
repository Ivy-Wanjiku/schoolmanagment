# School system (backend)

Install PostgreSQL and create an empty database and database user first. Then, in
PowerShell, set the connection URL for the current terminal (replace the values):

    .\.venv\Scripts\Activate.ps1
    $env:DATABASE_URL = "postgresql://USER:PASSWORD@localhost:5432/DATABASE"
    $env:DEBUG = "1"
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Add users (set their role), classrooms and learners at the Django admin URL. In development,
it defaults to `/admin/`; set `ADMIN_PATH` to choose another path.
The web login creates a server-side session cookie. Browser API requests use the same-site
`/api/` proxy and include CSRF tokens for writes.
Charge fees by adding an Entry in admin: account=fees, negative amount.

M-Pesa: set MPESA_CONSUMER_KEY, MPESA_CONSUMER_SECRET, MPESA_SHORTCODE, MPESA_PASSKEY,
MPESA_CALLBACK_SECRET and MPESA_CALLBACK_URL (public HTTPS, ending /api/mpesa/callback/<secret>/).
It points at the sandbox until MPESA_BASE_URL is changed to the live address.

Not done yet: Next.js frontend, recording canteen spending outside admin, a retry job for
payments whose callback never arrives.

## Web interface (login and assignments)

Terminal 1:

    $env:DATABASE_URL = "postgresql://USER:PASSWORD@localhost:5432/DATABASE"
    $env:DEBUG = "1"
    python manage.py migrate
    python manage.py runserver

Terminal 2:

    cd web
    npm install
    npm run dev

Open http://localhost:3000 and log in with an account created in the PostgreSQL database.
After login, users are routed to `/school/dashboard`, `/teacher/dashboard`, `/parent/dashboard`,
or `/learner/dashboard` based on their backend role.

## Deploying on Vercel

1. Create a hosted PostgreSQL database (Neon or Supabase) and copy its connection URL.
2. In **Project > Settings > Environment Variables**, add `SECRET_KEY`, `ALLOWED_HOSTS` (set to `.vercel.app`), `DATABASE_URL`, `ADMIN_PATH`, and `API_URL` (the HTTPS Django backend origin) for **Production**. `ADMIN_PATH` is required when `DEBUG` is off.
   Also set `ADMIN_WEB_PATH` to a private URL path for the Next.js platform-superuser console (for example, `ops-console`). It defaults to `/platform` locally and is required in production. The console has no public navigation link and uses separate superuser authentication.
3. Redeploy the Vercel project.
4. On your laptop, set the same `DATABASE_URL` in your terminal, then run:

       python manage.py migrate
       python manage.py createsuperuser
