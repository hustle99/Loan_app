# Complete Setup Guide

## Part 1: Run on Your Machine

### Step 1: Install Software
1. Python 3.10
   - Download: https://python.org/downloads
   - Verify: `python --version`
2. Anaconda
   - Download: https://anaconda.com/download
   - Verify: `conda --version`
3. PostgreSQL 15
   - Download: https://postgresql.org/download
   - Password: `postgres`
   - Port: `5432`
   - Verify: `psql --version`
4. VS Code
   - Download: https://code.visualstudio.com
   - Extensions: Python, Live Server, Jupyter, GitHub Copilot
5. Git
   - Download: https://git-scm.com
   - Verify: `git --version`

### Step 2: Setup Environment
```powershell
cd F:\Loan-App-2
conda create -n loanpredictor python=3.10 -y
conda activate loanpredictor
pip install -r .\backend\requirements.txt
```

Fastest setup option:
```powershell
powershell -ExecutionPolicy Bypass -File .\run-app.ps1
```

### Step 3: Setup Database
For the fastest local demo, you can skip PostgreSQL entirely because the project now defaults to SQLite.

SQLite demo:
- No install required.
- The database file is created automatically as `backend/loan_app.db`.

PostgreSQL option:
```powershell
psql -U postgres
CREATE DATABASE loandb;
\q
```

### Step 4: Configure .env
```powershell
copy .\backend\.env.example .\backend\.env
```

Default local value:
```env
DATABASE_URL=sqlite:///./loan_app.db
```

### Step 5: Download Dataset
Download `application_train.csv` from Kaggle's Home Credit Default Risk competition and place it in `data/`.

### Step 6: Train ML Model
```powershell
conda activate loanpredictor
cd F:\Loan-App-2\backend
python .\ml\train.py
```

### Step 7: Run Backend
```powershell
conda activate loanpredictor
cd F:\Loan-App-2\backend
uvicorn main:app --reload --port 8002
```
Test at `http://localhost:8002/health`

### Step 8: Run Frontend
Open `frontend/index.html` with Live Server or run:
```powershell
cd F:\Loan-App-2\frontend
python -m http.server 5500
```

### Step 9: Login and Test
- Admin: `admin@loanapp.com` / `Admin@123`
- Loan Officer: `officer@loanapp.com` / `Officer@123`
- User: `rahul.sharma@gmail.com` / `User@123`

Automated smoke test:
```powershell
cd F:\Loan-App-2
.\.venv\Scripts\python.exe .\smoke_test.py --base-url http://127.0.0.1:8002
```

Automated screenshot capture for Word documentation:
```powershell
cd F:\Loan-App-2
powershell -ExecutionPolicy Bypass -File .\capture-workflow.ps1 -StartApp
```

### Step 10: Test Checklist
- [ ] Landing page loads
- [ ] Login works
- [ ] Dashboard shows charts
- [ ] Submit loan application
- [ ] See AI prediction results
- [ ] Check history page
- [ ] Admin panel accessible
- [ ] PDF download works
- [ ] Export Excel works

## Part 2: Run on Another Machine

### Method 1: USB or Google Drive
1. Zip the `Loan-App-2` folder.
2. Copy it to the new machine.
3. Extract it.
4. Follow Part 1.

### Method 2: GitHub
Sender:
```powershell
git init
git add .
git commit -m "Initial production-ready loan predictor"
git remote add origin <repo-url>
git push -u origin main
```

Receiver:
```powershell
git clone <repo-url>
cd Loan-App-2
```

### Method 3: Free Cloud
- Frontend: Vercel or Netlify
- Backend: Render
- Database: Railway or Render PostgreSQL

## Part 3: Common Errors and Fixes
- `ModuleNotFoundError`
  - Run `pip install -r .\backend\requirements.txt`
- Database connection failed
  - If using SQLite, verify `DATABASE_URL=sqlite:///./loan_app.db`
  - If using PostgreSQL, verify PostgreSQL is running and `DATABASE_URL` is correct
- Model file not found
  - Run `python .\ml\train.py`
- CORS error
  - Check `main.py` CORS settings and `frontend/js/config.js`
- Port already in use
  - Run `powershell -ExecutionPolicy Bypass -File .\run-app.ps1`
  - Or change the backend port inside `frontend/js/config.js` and restart
- `psql` not recognized
  - Add `C:\Program Files\PostgreSQL\15\bin` to PATH
