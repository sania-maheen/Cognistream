# Python Environment Setup

CogniStream targets **Python 3.12+** for ingestion, Polars processing, analytics, and FastAPI services. Apache Airflow runs in isolated Linux Docker containers defined under `airflow/`.

## 1. Create a Virtual Environment

On Windows PowerShell (explicitly using Python 3.12):

```powershell
& "C:\Users\sania\AppData\Local\Programs\Python\Python312\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

## 2. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 3. Configure Environment Variables

Copy `.env.example` to `.env` and adjust any credentials or threshold overrides:

```powershell
Copy-Item .env.example .env
```

## 4. Verify Installation

```bash
python -c "import polars, pandas, pydantic, fastapi, clickhouse_connect, pytest; print('Environment ready')"
pytest
```
