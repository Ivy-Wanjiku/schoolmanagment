# School system (backend)

    pip install -r requirements.txt
    export DEBUG=1
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py test school
    python manage.py runserver

Add users (set their role), classrooms and learners at /admin/.
Log in: POST /api/login/ {username, password}, then send `Authorization: Token <token>`.
Charge fees by adding an Entry in admin: account=fees, negative amount.

M-Pesa: set MPESA_CONSUMER_KEY, MPESA_CONSUMER_SECRET, MPESA_SHORTCODE, MPESA_PASSKEY,
MPESA_CALLBACK_SECRET and MPESA_CALLBACK_URL (public HTTPS, ending /api/mpesa/callback/<secret>/).
It points at the sandbox until MPESA_BASE_URL is changed to the live address.

Not done yet: Next.js frontend, recording canteen spending outside admin, a retry job for
payments whose callback never arrives, PostgreSQL and deployment settings.

## Web interface (login and assignments)

Terminal 1:

    export DEBUG=1
    python manage.py migrate
    python manage.py seed_demo
    python manage.py runserver

Terminal 2:

    cd web
    npm install
    npm run dev

Open http://localhost:3000 and log in as teacher, parent or learner (password demo12345).
Before going live, move the login token from sessionStorage to an httpOnly cookie.
