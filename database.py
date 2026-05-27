# database.py
# ============================================================
# Database Layer — Supabase Python Client
# Implements CRUD + complex queries + transactions
# ============================================================

from __future__ import annotations
import psycopg2
import psycopg2.extras
from contextlib import contextmanager
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY, DATABASE_URL


# ── Supabase REST client (for simple CRUD) ────────────────────
def get_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)


# ── Raw PostgreSQL connection (for transactions / locking) ────
@contextmanager
def get_pg_conn():
    """Context manager that yields a psycopg2 connection with autocommit=False."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ══════════════════════════════════════════════════════════════
# CANDIDATES
# ══════════════════════════════════════════════════════════════

def add_candidate(name: str, email: str, phone: str,
                  experience: int, education: str, skills: list[str]) -> dict:
    """Insert a candidate + their skills atomically (Transaction 1 pattern)."""
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Insert candidate
        cur.execute(
            """INSERT INTO candidates (name, email, phone, experience, education)
               VALUES (%s, %s, %s, %s, %s) RETURNING *""",
            (name, email, phone, experience, education)
        )
        candidate = dict(cur.fetchone())

        # SAVEPOINT after inserting candidate
        cur.execute("SAVEPOINT after_candidate")

        # Insert skills
        for skill in skills:
            skill = skill.strip()
            if skill:
                cur.execute(
                    "INSERT INTO candidate_skills (candidate_id, skill) VALUES (%s, %s)",
                    (candidate["candidate_id"], skill)
                )

        return candidate


def get_all_candidates() -> list[dict]:
    sb = get_supabase()
    res = sb.table("candidates").select("*, candidate_skills(skill)").execute()
    return res.data


def get_candidate_skills(candidate_id: int) -> list[str]:
    sb  = get_supabase()
    res = sb.table("candidate_skills").select("skill").eq("candidate_id", candidate_id).execute()
    return [r["skill"] for r in res.data]


def delete_candidate(candidate_id: int):
    sb = get_supabase()
    sb.table("candidates").delete().eq("candidate_id", candidate_id).execute()


# ══════════════════════════════════════════════════════════════
# JOBS
# ══════════════════════════════════════════════════════════════

def add_job(job_title: str, min_experience: int, skills: list[str]) -> dict:
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute(
            "INSERT INTO jobs (job_title, min_experience) VALUES (%s, %s) RETURNING *",
            (job_title, min_experience)
        )
        job = dict(cur.fetchone())

        cur.execute("SAVEPOINT after_job")

        for skill in skills:
            skill = skill.strip()
            if skill:
                cur.execute(
                    "INSERT INTO job_skills (job_id, skill) VALUES (%s, %s)",
                    (job["job_id"], skill)
                )
        return job


def get_all_jobs() -> list[dict]:
    sb  = get_supabase()
    res = sb.table("jobs").select("*, job_skills(skill)").execute()
    return res.data


def get_job_skills(job_id: int) -> list[str]:
    sb  = get_supabase()
    res = sb.table("job_skills").select("skill").eq("job_id", job_id).execute()
    return [r["skill"] for r in res.data]


# ══════════════════════════════════════════════════════════════
# APPLICATIONS
# ══════════════════════════════════════════════════════════════

def apply_for_job(candidate_id: int, job_id: int, apply_date: str) -> dict:
    sb  = get_supabase()
    res = sb.table("applications").insert({
        "candidate_id": candidate_id,
        "job_id":       job_id,
        "apply_date":   apply_date,
        "status":       "Pending"
    }).execute()
    return res.data[0]


def get_all_applications() -> list[dict]:
    sb  = get_supabase()
    res = sb.table("applications").select(
        "*, candidates(name, email, experience), jobs(job_title, min_experience)"
    ).execute()
    return res.data


def get_applications_by_candidate(candidate_id: int) -> list[dict]:
    sb  = get_supabase()
    res = sb.table("applications").select(
        "*, jobs(job_title, min_experience)"
    ).eq("candidate_id", candidate_id).execute()
    return res.data


# ══════════════════════════════════════════════════════════════
# SCREENING RESULTS
# ══════════════════════════════════════════════════════════════

def insert_screening_result(application_id: int, score: float,
                             shortlisted: bool, feedback: str) -> dict:
    """
    Inserts a screening result. The DB trigger 'after_screening_insert' will
    automatically update the application status to 'Under Review', and
    'auto_shortlist_trigger' will set it to 'Shortlisted' or 'Rejected'.
    """
    sb  = get_supabase()
    res = sb.table("screening_results").insert({
        "application_id": application_id,
        "score":          score,
        "shortlisted":    shortlisted,
        "feedback":       feedback
    }).execute()
    return res.data[0]


def get_screening_result(application_id: int) -> dict | None:
    sb  = get_supabase()
    res = sb.table("screening_results").select("*").eq(
        "application_id", application_id
    ).execute()
    return res.data[0] if res.data else None


def update_screening_result(application_id: int, score: float,
                             feedback: str) -> dict:
    """Transaction 5: Recruiter feedback/score update with concurrency safety."""
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        # Row-level lock (concurrency control)
        cur.execute(
            "SELECT * FROM screening_results WHERE application_id = %s FOR UPDATE",
            (application_id,)
        )
        cur.execute(
            """UPDATE screening_results
               SET score = %s, feedback = %s
               WHERE application_id = %s
               RETURNING *""",
            (score, feedback, application_id)
        )
        return dict(cur.fetchone())


# ══════════════════════════════════════════════════════════════
# COMPLEX QUERIES (Chapter 3)
# ══════════════════════════════════════════════════════════════

def query_avg_experience() -> float:
    """Aggregate: Average candidate experience."""
    with get_pg_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT AVG(experience) FROM candidates")
        result = cur.fetchone()[0]
    return float(result) if result else 0.0


def query_union_experienced_or_sw_dev() -> list[dict]:
    """
    Sets (UNION): Candidates with > 2 yrs experience
    OR who applied for 'Software Developer'.
    """
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT name FROM candidates WHERE experience > 2
            UNION
            SELECT c.name
            FROM   candidates c
            JOIN   applications a ON c.candidate_id = a.candidate_id
            JOIN   jobs         j ON a.job_id        = j.job_id
            WHERE  j.job_title = 'Software Developer'
        """)
        return [dict(r) for r in cur.fetchall()]


def query_above_avg_experience_applicants() -> list[dict]:
    """Subquery: Candidates who applied for jobs with above-average min experience."""
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT * FROM candidates
            WHERE candidate_id IN (
                SELECT candidate_id FROM applications
                WHERE job_id IN (
                    SELECT job_id FROM jobs
                    WHERE min_experience >= (SELECT AVG(min_experience) FROM jobs)
                )
            )
        """)
        return [dict(r) for r in cur.fetchall()]


def query_full_report() -> list[dict]:
    """Join query: Full report — candidate name, job title, status, date."""
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT c.name, j.job_title, a.status, a.apply_date,
                   COALESCE(r.score, 0)          AS score,
                   COALESCE(r.shortlisted, FALSE) AS shortlisted
            FROM   candidates c
            JOIN   applications      a ON c.candidate_id   = a.candidate_id
            JOIN   jobs              j ON a.job_id          = j.job_id
            LEFT   JOIN screening_results r ON a.application_id = r.application_id
            ORDER  BY r.score DESC NULLS LAST
        """)
        return [dict(r) for r in cur.fetchall()]


def query_high_scorers() -> list[dict]:
    """View: Candidates with score > 80."""
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM high_scorer_view ORDER BY score DESC")
        return [dict(r) for r in cur.fetchall()]


def query_pending_notifications() -> list[str]:
    """Cursor-equivalent: Notification for every pending candidate."""
    with get_pg_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM fn_notify_pending()")
        return [r[0] for r in cur.fetchall()]


def query_skill_stats() -> list[dict]:
    """Aggregate: How many candidates have each skill."""
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT skill, COUNT(*) AS candidate_count
            FROM   candidate_skills
            GROUP  BY skill
            ORDER  BY candidate_count DESC
        """)
        return [dict(r) for r in cur.fetchall()]


# ══════════════════════════════════════════════════════════════
# TRANSACTION DEMOS (Chapter 5)
# ══════════════════════════════════════════════════════════════

def transaction_demo_savepoint(candidate_id: int, job_id: int,
                                apply_date: str) -> str:
    """
    Transaction 1: Insert Application + (optionally fail) Screening with SAVEPOINT.
    """
    with get_pg_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        log = []

        # Step 1: Insert Application
        cur.execute(
            """INSERT INTO applications (candidate_id, job_id, apply_date, status)
               VALUES (%s, %s, %s, 'Pending') RETURNING application_id""",
            (candidate_id, job_id, apply_date)
        )
        app_id = cur.fetchone()["application_id"]
        log.append(f"✅ Step 1: Application {app_id} inserted.")

        # SAVEPOINT after application
        cur.execute("SAVEPOINT after_application")
        log.append("💾 SAVEPOINT after_application created.")

        # Step 2: Attempt invalid screening (score > 100 would violate constraint)
        try:
            cur.execute(
                """INSERT INTO screening_results (application_id, score, feedback)
                   VALUES (%s, 999, 'Invalid score')""",
                (app_id,)
            )
        except Exception as e:
            log.append(f"⚠️  Step 2 failed (expected): {e}")
            conn.execute("ROLLBACK TO SAVEPOINT after_application")
            log.append("↩️  ROLLBACK TO SAVEPOINT after_application.")

        # Step 3: Insert valid screening result
        cur.execute(
            """INSERT INTO screening_results (application_id, score, feedback)
               VALUES (%s, 78.0, 'Needs more experience')""",
            (app_id,)
        )
        log.append("✅ Step 3: Valid screening result inserted (score=78.0).")
        log.append("✔️  COMMIT — all valid changes saved.")

    return "\n".join(log)


def transaction_demo_batch_rollback() -> str:
    """Transaction 3: Batch insert with intentional rollback on duplicate."""
    log = []
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO jobs (job_title, min_experience) VALUES ('Temp Role', 0)"
        )
        log.append("✅ First insert succeeded.")
        cur.execute(
            "INSERT INTO jobs (job_title, min_experience) VALUES ('Temp Role', 0)"
        )
        log.append("✅ Second insert succeeded.")
        conn.commit()
        log.append("✔️  COMMIT — batch saved.")
    except Exception as e:
        conn.rollback()
        log.append(f"⚠️  Error: {e}")
        log.append("↩️  Full ROLLBACK — no changes saved.")
    finally:
        conn.close()
    return "\n".join(log)
