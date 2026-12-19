# Gold invoice system

Django + SQLite. Login required everywhere. Invoices print to A4 / PDF from the browser.

## Deploy on PythonAnywhere (suggested)
1. Upload this folder (or `git clone`) to `~/gold-invoice`.
2. `mkvirtualenv gold --python=python3.11 && pip install -r requirements.txt`
3. Web tab > Add a new web app > Manual configuration (same Python). Set virtualenv to `~/.virtualenvs/gold`.
4. Edit the WSGI file so it contains only:
   ```python
   import os, sys
   sys.path.insert(0, "/home/YOURUSER/gold-invoice")
   os.environ["SECRET_KEY"] = "paste-a-long-random-string"
   os.environ["ALLOWED_HOSTS"] = "YOURUSER.pythonanywhere.com"
   os.environ["GOLD_API_KEY"] = "your-gold-api-key"
   os.environ["INVOICE_START_NUMBER"] = "3776"   # next invoice number
   from goldinvoice.wsgi import application
   ```
5. In a Bash console: `cd ~/gold-invoice && python manage.py migrate && python manage.py collectstatic --noinput && python manage.py createsuperuser`
6. Web tab > Static files: URL `/static/` -> `/home/YOURUSER/gold-invoice/staticfiles`. Turn on Force HTTPS. Reload.
7. Tasks tab > daily: `BACKUP_PASSWORD='long-secret' ~/.virtualenvs/gold/bin/python ~/gold-invoice/backup.py`

Admin (users, corrections): `/manage/`. Gold rate provider: set `GOLD_API_URL` / edit `invoices/gold.py` for another API.
