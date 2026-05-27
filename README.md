# 🤖 AI Resume Screening System
### 21CSC205P — Database Management Systems | SRM IST

**Authors:** Devansh Verma (RA2411026011147) · Amaira Malik (RA2411026011127)  
**Guide:** Dr. R. Beaulah Jeyavathana

---

## 📁 Project Structure

```
ai_resume_screening/
├── app.py            ← Streamlit frontend (Chapter 6)
├── database.py       ← DB layer: CRUD, complex queries, transactions (Ch. 2–5)
├── screening.py      ← AI scoring engine
├── config.py         ← Supabase credentials (EDIT THIS FIRST)
├── setup_db.sql      ← Full DDL: tables, triggers, views, functions (Ch. 2–3)
├── requirements.txt  ← Python dependencies
└── README.md
```

---

## ⚙️ Setup (Step-by-Step)

### Step 1 — Create a Supabase Project
1. Go to [https://supabase.com](https://supabase.com) and sign up (free)
2. Click **New Project**, enter a name and database password
3. Wait ~2 minutes for the project to spin up

### Step 2 — Get Your Credentials
From the Supabase Dashboard:
- **Project URL** → Settings → API → `Project URL`
- **API Key** → Settings → API → `anon public` key
- **Database URL** → Settings → Database → **URI** (Connection String) → Python tab

### Step 3 — Configure `config.py`
```python
SUPABASE_URL = "https://your-project-id.supabase.co"
SUPABASE_KEY = "your-anon-key-here"
DATABASE_URL = "postgresql://postgres:your-password@db.your-project-id.supabase.co:5432/postgres"
```

### Step 4 — Run the SQL Setup
1. In Supabase Dashboard → **SQL Editor** → New Query
2. Paste the entire contents of **`setup_db.sql`**
3. Click **Run** — this creates all tables, triggers, views, functions, and sample data

### Step 5 — Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 6 — Launch the App
```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 🗃️ Database Schema (5NF)

```
candidates         (candidate_id PK, name, email UNIQUE, phone, experience, education)
candidate_skills   (id PK, candidate_id FK, skill)          ← 4NF
jobs               (job_id PK, job_title, min_experience)
job_skills         (id PK, job_id FK, skill)                ← 1NF (atomic)
applications       (application_id PK, candidate_id FK, job_id FK, apply_date, status)
screening_results  (result_id PK, application_id FK UNIQUE, score, shortlisted, feedback)
recruiters         (recruiter_id PK, name, email UNIQUE)
audit_log          (log_id PK, table_name, operation, record_id, changed_at)
```

---

## 🧠 DBMS Concepts Implemented

| Chapter | Concept | Where |
|---------|---------|-------|
| 2 | DDL (CREATE TABLE, constraints) | `setup_db.sql` |
| 2 | DML (INSERT, UPDATE, DELETE) | `database.py`, `app.py` |
| 3 | Aggregate functions (AVG, COUNT) | `database.py → query_avg_experience()` |
| 3 | Constraints (PK, FK, UNIQUE, CHECK) | `setup_db.sql` |
| 3 | Sets (UNION) | `database.py → query_union_experienced_or_sw_dev()` |
| 3 | Subqueries | `database.py → query_above_avg_experience_applicants()` |
| 3 | Joins (INNER, LEFT JOIN) | `database.py → query_full_report()` |
| 3 | Views | `setup_db.sql → high_scorer_view, application_report_view` |
| 3 | Triggers | `setup_db.sql → after_screening_insert, auto_shortlist_trigger` |
| 3 | Cursor (via PL/pgSQL function) | `setup_db.sql → fn_notify_pending()` |
| 4 | Normalization 1NF–5NF | `job_skills`, `candidate_skills` tables |
| 5 | Transactions (BEGIN/COMMIT/ROLLBACK) | `database.py → get_pg_conn()` |
| 5 | SAVEPOINTs | `database.py → transaction_demo_savepoint()` |
| 5 | Concurrency control (SELECT FOR UPDATE) | `database.py → update_screening_result()` |
| 5 | Audit log | `setup_db.sql → audit_log + trigger` |
| 6 | Frontend | `app.py` (Streamlit) |
| 6 | Backend | `database.py`, `screening.py` |

---

## 🤖 AI Scoring Algorithm

```
Score = Skill Match Score (60%) + Experience Score (40%)

Skill Match  = (matched_skills / required_skills) × 60
Experience   = (candidate_exp / min_exp) × 40  [capped, with partial credit]

Score ≥ 70  → SHORTLISTED
Score < 70  → REJECTED
```

The trigger `auto_shortlist_trigger` automatically sets Application.status = 'Shortlisted' or 'Rejected' whenever a Screening_Result is inserted.

---

## 📱 App Pages

| Page | Features |
|------|----------|
| Dashboard | KPIs, top scorers, score distribution chart, pending notifications |
| Candidates | Register with skills (atomic), view all, delete |
| Jobs | Post with required skills (1NF), view all |
| Applications | Submit application, view all with status |
| AI Screening | Single + bulk screening, recruiter override with row lock |
| Analytics | Live SQL queries (aggregate, set, subquery, join, view, cursor) |
| Transactions | Interactive demos of SAVEPOINT, ROLLBACK, locking |
