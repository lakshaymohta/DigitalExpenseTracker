# Expense Tracker

A simple full‑stack Expense Tracker with a Flask (Python) backend and a static HTML/CSS/JS frontend.

- Backend: `backend/` (Flask + SQLite + PyJWT)
- Frontend: `frontend/` (vanilla HTML/CSS/JS + Chart.js)

## Project Structure

```
index.html                 # simple redirect or entry file
backend/
  app.py                   # Flask app entry
  db.py                    # DB helpers (SQLite)
  ai.py                    # Optional AI helpers
  requirements.txt         # Python dependencies
frontend/
  index.html               # Dashboard
  transactions.html        # Transactions page
  charts.html              # Charts/Reports page
  css/style.css            # Styles
  js/app.js                # Shared helpers & API wrapper
  js/dashboard.js          # Dashboard page logic
  js/transactions.js       # Transactions page logic
  js/charts.js             # Charts page logic
```

## Local Development

1. Create and activate a virtual environment (Windows PowerShell):

```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Initialize the database (if your app exposes a helper):

```powershell
python -c "from db import initDB; initDB(); print('DB ready')"
```

3. Run the backend:

```powershell
python app.py
```

4. Open the frontend files directly in the browser (no build step needed):
- `frontend/index.html`
- `frontend/transactions.html`
- `frontend/charts.html`

The frontend expects the API at `http://localhost:5000/api` (see `frontend/js/app.js`).

## Creating a GitHub Repository

Git isn’t detected in this environment yet. Use either GitHub Desktop (easiest) or install Git (and optionally GitHub CLI) and push from PowerShell.

### Option A: GitHub Desktop (GUI)
1. Install: https://desktop.github.com/
2. File → Add Local Repository → Choose this folder `e:\projects\expenseTracker`
3. Commit all files (message: "Initial commit")
4. Publish repository (choose private/public)

### Option B: Git + GitHub CLI (PowerShell)
1. Install tools (Windows 10/11):

```powershell
# Install Git
winget install --id Git.Git -e

# (Optional) Install GitHub CLI for easy repo creation
winget install --id GitHub.cli -e
```

2. Initialize and commit locally:

```powershell
cd e:\projects\expenseTracker
git init
git add .
git commit -m "Initial commit"
```

3. Create repo and push (with GitHub CLI):

```powershell
# Login if prompted
gh auth login

# Create repo in your GitHub account, set remote=origin, and push
gh repo create expenseTracker --private --source . --remote origin --push
```

4. Or create the repo manually on github.com and push with Git only:

```powershell
# Replace <your-username>
 git remote add origin https://github.com/<your-username>/expenseTracker.git
 git branch -M main
 git push -u origin main
```

## Notes
- The `.gitignore` excludes Python caches, virtual envs, SQLite databases (`*.db`), and editor files.
- If you want your DB file tracked, remove `*.db` from `.gitignore`.
- For environment secrets, use a `.env` and keep it out of Git (already ignored).

## License
Choose a license (MIT is common) and add a `LICENSE` file if you plan to open-source.
