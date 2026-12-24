# BautroBook

BautroBook is a web development project for sharing album reviews. It uses vanilla HTML, CSS, and JavaScript with a FastAPI backend and a local SQLite database.

## Clone the project

Install Git and Python 3.14, then clone the repository.

```sh
git clone https://github.com/apaolol/BAUTRO_EXAM.git
cd BAUTRO_EXAM
```

## Terminal 1 · Start the backend on port 8000

**Windows PowerShell**

```powershell
cd backend
python -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m alembic upgrade head

$env:BAUTROBOOK_SEED_PASSWORD = "BautroBook-demo-2026"
& $python -m app.seed

$env:BAUTROBOOK_JWT_SECRET = (& $python -c "import secrets; print(secrets.token_hex(32))")
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**macOS or Linux**

```sh
cd backend
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m alembic upgrade head

export BAUTROBOOK_SEED_PASSWORD="BautroBook-demo-2026"
.venv/bin/python -m app.seed

export BAUTROBOOK_JWT_SECRET="$(.venv/bin/python -c 'import secrets; print(secrets.token_hex(32))')"
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The migration creates the database tables. The seed command adds four album reviews and three demo accounts. Rerunning it with those accounts present leaves the existing data and passwords intact. Keep this terminal open.

## Terminal 2 · Start the frontend on port 5500

Open a second terminal in the project root, `BAUTRO_EXAM`.

**Windows PowerShell**

```powershell
.\backend\.venv\Scripts\python.exe serve_frontend.py
```

**macOS or Linux**

```sh
./backend/.venv/bin/python serve_frontend.py
```

Keep both terminals open. Open the site and select **Already Have an Account?** to log in with username `demo.reader` and password `BautroBook-demo-2026`. The `demo.reviewer` and `demo.listener` accounts use the same local demo password. [Open BautroBook](http://127.0.0.1:5500/)

The frontend is served on port 5500 and calls the API on port 8000 through CORS. The backend also provides interactive API documentation. [FastAPI Swagger UI](http://127.0.0.1:8000/docs)
