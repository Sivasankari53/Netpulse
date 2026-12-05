# NetPulse Django workspace

This is the independent Hands-on 8 version. It has its own SQLite database and does not connect to the FastAPI/React application.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py check
python manage.py test devices
python manage.py seed_devices
python manage.py runserver 127.0.0.1:8085
```

Open the dashboard at `http://127.0.0.1:8085/`, inventory at `/devices/`, and Django Admin at `/admin/`. Create an administrator interactively with `python manage.py createsuperuser`.

The dashboard and inventory are rendered using Django templates. The inventory filters are server-side ORM queries; the idempotent seed command inserts demo rows without changing existing devices. For a fresh database the seed includes 15 devices: 11 online, 4 offline, across five locations.