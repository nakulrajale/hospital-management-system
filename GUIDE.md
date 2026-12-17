# Step-by-step guide

## Step 1: Install the tools
Install Python 3.10 or newer (on Windows tick "Add Python to PATH"), Git, and VS Code.
Create a free account on github.com.

## Step 2: Run the project
Unzip, open the folder in VS Code, open a terminal and follow "Run locally" in README.md.
If PowerShell blocks the activate script, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Step 3: Try the whole workflow
1. Log in as `admin1`: add a department, a staff member and a shift.
2. Log in as `patient1`: book an appointment (Mon-Sat, 09:00-17:00, on the hour or half hour).
3. Log in as `doctor1`: open the patient, add a medical record and a prescription, complete the
   appointment (only on or after its date).
4. Log in as `pharma1`: dispense the prescription.

## Step 4: Understand the code (read in this order)
| Order | File | What to learn |
|---|---|---|
| 1 | `config/settings.py` | Installed apps, database, custom user model |
| 2 | `accounts/models.py` | One User model with a `role` field |
| 3 | `hospital/models.py` | Tables, relationships, validation, the double-booking constraint |
| 4 | `accounts/decorators.py` | How `role_required` blocks other roles |
| 5 | `accounts/forms.py`, `accounts/views.py` | Patient registration |
| 6 | `hospital/forms.py` | Forms and validation |
| 7 | `hospital/urls.py`, `hospital/views.py` | Request -> view -> template, CRUD |
| 8 | `templates/`, `static/` | Page layout, CSS, JavaScript |
| 9 | `hospital/tests.py` | What is checked automatically |

After changing a model, run `python manage.py makemigrations` and then `python manage.py migrate`.

## Step 5: Push to GitHub
On GitHub choose **New repository**, name it `hospital-management-system`, and leave
"Add a README" unticked. Then, in the project folder:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git init
git add .gitignore requirements.txt manage.py config
git commit -m "Set up Django project"
git add accounts
git commit -m "Add custom user, roles and authentication"
git add hospital
git commit -m "Add hospital models, forms, views and tests"
git add templates static
git commit -m "Add templates, styles and scripts"
git add README.md GUIDE.md
git commit -m "Add documentation"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/hospital-management-system.git
git push -u origin main
```
Git opens a browser window to sign in (or asks for a personal access token, not your password).
These commits organise the upload; the app runs once all of them are in place.

## Step 6 (optional): Put it online
GitHub stores code but does not run Django (GitHub Pages serves static sites only).
PythonAnywhere has a free account you can use. Check its current limits before you start.

1. Open a Bash console there and run:
```bash
git clone https://github.com/YOUR_USERNAME/hospital-management-system.git
cd hospital-management-system
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic
python manage.py createsuperuser
```
(For a private repository, GitHub will ask for a token.)

2. **Web** tab: Add a new web app -> Manual configuration -> pick the same Python version as
`python3 --version` in the console.
3. Set **Virtualenv** to `/home/YOURNAME/hospital-management-system/venv`.
4. Replace the WSGI file contents with:
```python
import os, sys
sys.path.insert(0, "/home/YOURNAME/hospital-management-system")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "False"
os.environ["DJANGO_SECRET_KEY"] = "PASTE-A-LONG-RANDOM-VALUE"
os.environ["DJANGO_ALLOWED_HOSTS"] = "YOURNAME.pythonanywhere.com"
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```
Generate the key with `python -c "import secrets; print(secrets.token_urlsafe(50))"`.
Never commit it to GitHub.

5. Under **Static files** map URL `/static/` to `/home/YOURNAME/hospital-management-system/staticfiles`.
6. Turn on **Force HTTPS**, then press **Reload**.

Use only made-up patient data. This is a learning project, not ready for real medical records.

## Ideas to extend it
Billing, medicine stock, email reminders, PDF prescriptions, PostgreSQL.
