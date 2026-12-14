# SQLite Setup Guide

The app uses Python's built-in `sqlite3` module, so no database server or extra
database driver is required. The database and tables are created automatically
when the app starts.

## Run the app

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

By default, data is stored in `rescue_data.db` next to `app.py`. Requests,
teams, and resource counts are loaded at startup and saved as they change.

To use a different database location, set `RESCUE_DB_PATH` in `.env` (copy
`.env.example` as a starting point) or in your process environment. Relative
paths are resolved from the project directory.

To clear saved data, use the **Reset all demo data** action on the Resources
page. This clears the records in the database; the app then recreates its
default teams and resource pools.
