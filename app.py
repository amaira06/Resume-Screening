# app.py
# ============================================================
# AI Resume Screening System — Streamlit Frontend
# 21CSC205P DBMS Mini Project
# ============================================================

import streamlit as st
import pandas as pd
from datetime import date

import database as db
import screening  as sc

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title  = "AI Resume Screening",
    page_icon   = "🤖",
    layout      = "wide",
    initial_sidebar_state = "expanded",
)

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header{font-size:2.2rem;font-weight:800;color:#1e3a5f;margin-bottom:0.2rem;}
    .sub-header {font-size:1.0rem;color:#555;margin-bottom:1.5rem;}
    .score-high  {color:#16a34a;font-weight:700;}
    .score-mid   {color:#d97706;font-weight:700;}
    .score-low   {color:#dc2626;font-weight:700;}
    .card        {background:#f8fafc;border-radius:10px;padding:16px;border:1px solid #e2e8f0;}
    .badge-short {background:#dcfce7;color:#166534;padding:3px 10px;border-radius:999px;font-size:.8rem;}
    .badge-rej   {background:#fee2e2;color:#991b1b;padding:3px 10px;border-radius:999px;font-size:.8rem;}
    .badge-pend  {background:#fef9c3;color:#854d0e;padding:3px 10px;border-radius:999px;font-size:.8rem;}
</style>
""", unsafe_allow_html=True)

# ── Sidebar Navigation ────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 AI Resume Screening")
    st.markdown("*21CSC205P DBMS Project*")
    st.divider()
    page = st.radio(
        "Navigate",
        [
            "🏠 Dashboard",
            "👤 Candidates",
            "💼 Jobs",
            "📋 Applications",
            "🧠 AI Screening",
            "📊 Analytics & Queries",
            "🔄 Transactions Demo",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("SRM Institute of Science & Technology")
    st.caption("Devansh Verma | Amaira Malik")


# ══════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════
if page == "🏠 Dashboard":
    st.markdown('<div class="main-header">🤖 AI Resume Screening System</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Automated recruitment powered by database intelligence</div>', unsafe_allow_html=True)

    # KPI cards
    try:
        candidates   = db.get_all_candidates()
        jobs         = db.get_all_jobs()
        applications = db.get_all_applications()
        report       = db.query_full_report()
        screened     = [r for r in report if r["score"] > 0]
        shortlisted  = [r for r in report if r["shortlisted"]]

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("👤 Candidates",    len(candidates))
        c2.metric("💼 Jobs Posted",   len(jobs))
        c3.metric("📋 Applications",  len(applications))
        c4.metric("🧠 Screened",      len(screened))
        c5.metric("✅ Shortlisted",   len(shortlisted))

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📈 Top Shortlisted Candidates")
            high = db.query_high_scorers()
            if high:
                df = pd.DataFrame(high)[["name","job_title","score","shortlisted"]]
                df.columns = ["Candidate","Job","Score","Shortlisted"]
                df["Score"] = df["Score"].astype(float)
                st.dataframe(df.sort_values("Score", ascending=False), use_container_width=True)
            else:
                st.info("No candidates screened yet. Run AI Screening first.")

        with col2:
            st.subheader("📊 Score Distribution")
            if screened:
                df_s = pd.DataFrame(screened)
                df_s["score"] = df_s["score"].astype(float)
                bins = [0,50,70,85,100]
                labels = ["<50 (Low)","50-70 (Mid)","70-85 (Good)","85+ (Excellent)"]
                df_s["bracket"] = pd.cut(df_s["score"], bins=bins, labels=labels)
                bracket_counts = df_s["bracket"].value_counts().sort_index()
                st.bar_chart(bracket_counts)
            else:
                st.info("Screen candidates to see distribution.")

        # Pending notifications
        st.subheader("🔔 Pending Review Notifications")
        notifs = db.query_pending_notifications()
        if notifs:
            for n in notifs:
                st.warning(n)
        else:
            st.success("No pending applications — all reviewed!")

    except Exception as e:
        st.error(f"Database connection error: {e}")
        st.info("Please configure your Supabase credentials in `config.py` and run `setup_db.sql`.")


# ══════════════════════════════════════════════════════════════
# PAGE: CANDIDATES
# ══════════════════════════════════════════════════════════════
elif page == "👤 Candidates":
    st.title("👤 Candidate Management")

    tab1, tab2 = st.tabs(["➕ Add Candidate", "📋 View All Candidates"])

    with tab1:
        st.subheader("Register New Candidate")
        with st.form("candidate_form"):
            col1, col2 = st.columns(2)
            name       = col1.text_input("Full Name *")
            email      = col2.text_input("Email Address *")
            phone      = col1.text_input("Phone Number *")
            experience = col2.number_input("Years of Experience", min_value=0, max_value=50, value=0)
            education  = st.text_input("Education (e.g., B.Tech, M.Tech)")
            skills_raw = st.text_input(
                "Skills (comma-separated) *",
                placeholder="Python, SQL, Machine Learning, TensorFlow"
            )
            submitted = st.form_submit_button("🚀 Register Candidate", type="primary")

            if submitted:
                if not name or not email or not phone or not skills_raw:
                    st.error("Please fill all required fields (*).")
                else:
                    try:
                        skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
                        result = db.add_candidate(name, email, phone, experience, education, skills)
                        st.success(f"✅ Candidate '{name}' registered with ID {result['candidate_id']}")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab2:
        st.subheader("All Registered Candidates")
        try:
            candidates = db.get_all_candidates()
            if candidates:
                rows = []
                for c in candidates:
                    skills_list = [s["skill"] for s in c.get("candidate_skills", [])]
                    rows.append({
                        "ID":         c["candidate_id"],
                        "Name":       c["name"],
                        "Email":      c["email"],
                        "Phone":      c["phone"],
                        "Experience": c["experience"],
                        "Education":  c["education"],
                        "Skills":     ", ".join(skills_list),
                    })
                df = pd.DataFrame(rows)
                st.dataframe(df, use_container_width=True)

                st.divider()
                st.caption("⚠️ Delete Candidate")
                del_id = st.number_input("Candidate ID to delete", min_value=1, step=1)
                if st.button("🗑️ Delete", type="secondary"):
                    db.delete_candidate(int(del_id))
                    st.success(f"Candidate {del_id} deleted.")
                    st.rerun()
            else:
                st.info("No candidates registered yet.")
        except Exception as e:
            st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════
# PAGE: JOBS
# ══════════════════════════════════════════════════════════════
elif page == "💼 Jobs":
    st.title("💼 Job Management")

    tab1, tab2 = st.tabs(["➕ Post a Job", "📋 View All Jobs"])

    with tab1:
        st.subheader("Post New Job Opening")
        with st.form("job_form"):
            col1, col2 = st.columns(2)
            title    = col1.text_input("Job Title *")
            min_exp  = col2.number_input("Minimum Experience (yrs) *", min_value=0, max_value=30, value=2)
            skills_r = st.text_input(
                "Required Skills (comma-separated) *",
                placeholder="Python, SQL, TensorFlow, Machine Learning"
            )
            submitted = st.form_submit_button("📢 Post Job", type="primary")

            if submitted:
                if not title or not skills_r:
                    st.error("Please fill all required fields.")
                else:
                    try:
                        skills = [s.strip() for s in skills_r.split(",") if s.strip()]
                        result = db.add_job(title, int(min_exp), skills)
                        st.success(f"✅ Job '{title}' posted with ID {result['job_id']}")
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab2:
        st.subheader("All Job Openings")
        try:
            jobs = db.get_all_jobs()
            if jobs:
                rows = []
                for j in jobs:
                    skills_list = [s["skill"] for s in j.get("job_skills", [])]
                    rows.append({
                        "Job ID":         j["job_id"],
                        "Title":          j["job_title"],
                        "Min Experience": j["min_experience"],
                        "Required Skills":    ", ".join(skills_list),
                    })
                st.dataframe(pd.DataFrame(rows), use_container_width=True)
            else:
                st.info("No jobs posted yet.")
        except Exception as e:
            st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════
# PAGE: APPLICATIONS
# ══════════════════════════════════════════════════════════════
elif page == "📋 Applications":
    st.title("📋 Application Management")

    tab1, tab2 = st.tabs(["➕ Submit Application", "📋 View All Applications"])

    with tab1:
        st.subheader("Submit a Job Application")
        try:
            candidates = db.get_all_candidates()
            jobs       = db.get_all_jobs()

            cand_map = {f"[{c['candidate_id']}] {c['name']}": c["candidate_id"] for c in candidates}
            job_map  = {f"[{j['job_id']}] {j['job_title']}": j["job_id"]        for j in jobs}

            with st.form("app_form"):
                selected_cand = st.selectbox("Select Candidate *", list(cand_map.keys()))
                selected_job  = st.selectbox("Select Job *",       list(job_map.keys()))
                apply_date    = st.date_input("Application Date",  value=date.today())
                submitted     = st.form_submit_button("📤 Submit Application", type="primary")

                if submitted:
                    cid = cand_map[selected_cand]
                    jid = job_map[selected_job]
                    try:
                        result = db.apply_for_job(cid, jid, str(apply_date))
                        st.success(f"✅ Application submitted! ID: {result['application_id']}")
                    except Exception as e:
                        st.error(f"Error: {e}")
        except Exception as e:
            st.error(f"Error loading data: {e}")

    with tab2:
        st.subheader("All Applications")
        try:
            apps = db.get_all_applications()
            if apps:
                rows = []
                for a in apps:
                    cand = a.get("candidates", {})
                    job  = a.get("jobs", {})
                    rows.append({
                        "App ID":     a["application_id"],
                        "Candidate":  cand.get("name", "—"),
                        "Job":        job.get("job_title", "—"),
                        "Apply Date": a["apply_date"],
                        "Status":     a["status"],
                    })
                df = pd.DataFrame(rows)
                # Color-code status
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No applications yet.")
        except Exception as e:
            st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════
# PAGE: AI SCREENING
# ══════════════════════════════════════════════════════════════
elif page == "🧠 AI Screening":
    st.title("🧠 AI Resume Screening")
    st.markdown("Automatically score candidates against job requirements using AI.")

    try:
        apps = db.get_all_applications()
        pending = [a for a in apps if a["status"] == "Pending"]

        if not pending:
            st.success("✅ All applications have been screened!")
        else:
            st.info(f"📋 {len(pending)} pending application(s) awaiting screening.")

        # ── Screen single application ─────────────────────────
        st.subheader("🎯 Screen a Specific Application")
        all_apps = db.get_all_applications()
        app_options = {
            f"[{a['application_id']}] {a['candidates']['name']} → {a['jobs']['job_title']} ({a['status']})": a
            for a in all_apps
        }

        selected_label = st.selectbox("Select Application", list(app_options.keys()))
        selected_app   = app_options[selected_label]
        app_id  = selected_app["application_id"]
        cand    = selected_app["candidates"]
        job     = selected_app["jobs"]

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Candidate**")
            st.write(f"Name: {cand['name']}")
            st.write(f"Experience: {cand['experience']} yr(s)")
            cand_skills = db.get_candidate_skills(selected_app["candidate_id"])
            st.write(f"Skills: {', '.join(cand_skills) or 'None listed'}")

        with col2:
            st.markdown("**Job**")
            st.write(f"Title: {job['job_title']}")
            st.write(f"Min Experience: {job['min_experience']} yr(s)")
            job_skills = db.get_job_skills(selected_app["job_id"])
            st.write(f"Required Skills: {', '.join(job_skills) or 'None listed'}")

        existing = db.get_screening_result(app_id)
        if existing:
            st.warning(f"Already screened — Score: {existing['score']} | Shortlisted: {existing['shortlisted']}")
            st.info(f"Feedback: {existing['feedback']}")

            st.subheader("✏️ Update Screening Result (Recruiter Override)")
            with st.form("update_form"):
                new_score    = st.slider("Adjusted Score", 0.0, 100.0, float(existing["score"]))
                new_feedback = st.text_area("Updated Feedback", value=existing["feedback"])
                if st.form_submit_button("💾 Update", type="primary"):
                    try:
                        db.update_screening_result(app_id, new_score, new_feedback)
                        st.success("✅ Score updated with row-level lock (concurrency safe).")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")
        else:
            if st.button("🚀 Run AI Screening", type="primary"):
                with st.spinner("Calculating AI score..."):
                    score, shortlisted, feedback = sc.calculate_ai_score(
                        candidate_skills   = cand_skills,
                        job_skills         = job_skills,
                        candidate_experience = cand["experience"],
                        min_experience       = job["min_experience"],
                    )

                # Display result
                colour_cls = "score-high" if score >= 80 else ("score-mid" if score >= 60 else "score-low")
                st.markdown(f"""
                <div class='card'>
                    <h3>Screening Result</h3>
                    <p>Score: <span class='{colour_cls}'>{score}</span> / 100</p>
                    <p>Decision: {'<span class="badge-short">✅ SHORTLISTED</span>' if shortlisted else '<span class="badge-rej">❌ REJECTED</span>'}</p>
                    <p>Feedback: {feedback}</p>
                </div>
                """, unsafe_allow_html=True)

                # Save to DB
                try:
                    db.insert_screening_result(app_id, score, shortlisted, feedback)
                    st.success("💾 Result saved to database (trigger auto-updated application status).")
                except Exception as e:
                    st.error(f"Save error: {e}")

        # ── Bulk screening ────────────────────────────────────
        st.divider()
        st.subheader("⚡ Bulk Screen All Pending Applications")
        if st.button("🔄 Screen All Pending", type="secondary"):
            progress = st.progress(0)
            results  = []
            pending  = [a for a in db.get_all_applications() if a["status"] == "Pending"]
            for i, app in enumerate(pending):
                cid  = app["candidate_id"]
                jid  = app["job_id"]
                cs   = db.get_candidate_skills(cid)
                js   = db.get_job_skills(jid)
                cand = app["candidates"]
                job  = app["jobs"]
                score, sl, fb = sc.calculate_ai_score(cs, js, cand["experience"], job["min_experience"])
                try:
                    db.insert_screening_result(app["application_id"], score, sl, fb)
                    results.append({
                        "Candidate": cand["name"],
                        "Job":       job["job_title"],
                        "Score":     score,
                        "Decision":  "✅ Shortlisted" if sl else "❌ Rejected",
                    })
                except Exception:
                    pass
                progress.progress((i + 1) / max(len(pending), 1))

            if results:
                st.success(f"✅ Screened {len(results)} applications.")
                st.dataframe(pd.DataFrame(results).sort_values("Score", ascending=False),
                             use_container_width=True)
            else:
                st.info("No pending applications to screen.")

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════
# PAGE: ANALYTICS & QUERIES
# ══════════════════════════════════════════════════════════════
elif page == "📊 Analytics & Queries":
    st.title("📊 Analytics & Complex Queries")
    st.markdown("Live execution of the SQL queries from Chapter 3 of the report.")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Aggregate", "Sets / UNION", "Subquery", "Joins", "Views & Cursor"
    ])

    with tab1:
        st.subheader("Q1: Average Candidate Experience (Aggregate)")
        st.code("SELECT AVG(experience) AS average_experience FROM candidates;", language="sql")
        try:
            avg = db.query_avg_experience()
            st.metric("Average Experience", f"{avg:.2f} yrs")
        except Exception as e:
            st.error(str(e))

    with tab2:
        st.subheader("Q2: UNION — Experience > 2 OR Applied for Software Developer (Sets)")
        st.code("""SELECT name FROM candidates WHERE experience > 2
UNION
SELECT c.name FROM candidates c
JOIN applications a ON c.candidate_id = a.candidate_id
JOIN jobs j ON a.job_id = j.job_id
WHERE j.job_title = 'Software Developer';""", language="sql")
        try:
            rows = db.query_union_experienced_or_sw_dev()
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        except Exception as e:
            st.error(str(e))

    with tab3:
        st.subheader("Q3: Subquery — Applied for Above-Average Min-Experience Jobs")
        st.code("""SELECT * FROM candidates WHERE candidate_id IN (
    SELECT candidate_id FROM applications WHERE job_id IN (
        SELECT job_id FROM jobs
        WHERE min_experience >= (SELECT AVG(min_experience) FROM jobs)
    )
);""", language="sql")
        try:
            rows = db.query_above_avg_experience_applicants()
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        except Exception as e:
            st.error(str(e))

    with tab4:
        st.subheader("Q4: JOIN — Full Application Report")
        st.code("""SELECT c.name, j.job_title, a.status, a.apply_date,
       COALESCE(r.score, 0) AS score
FROM candidates c
JOIN applications a ON c.candidate_id = a.candidate_id
JOIN jobs j ON a.job_id = j.job_id
LEFT JOIN screening_results r ON a.application_id = r.application_id
ORDER BY r.score DESC NULLS LAST;""", language="sql")
        try:
            rows = db.query_full_report()
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        except Exception as e:
            st.error(str(e))

    with tab5:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Q5: View — High Scorers (score > 80)")
            st.code("SELECT * FROM high_scorer_view ORDER BY score DESC;", language="sql")
            try:
                rows = db.query_high_scorers()
                st.dataframe(pd.DataFrame(rows), use_container_width=True)
            except Exception as e:
                st.error(str(e))
        with col2:
            st.subheader("Q6: Cursor Function — Pending Notifications")
            st.code("SELECT * FROM fn_notify_pending();", language="sql")
            try:
                notifs = db.query_pending_notifications()
                for n in notifs:
                    st.warning(n)
                if not notifs:
                    st.success("No pending applications!")
            except Exception as e:
                st.error(str(e))

        st.divider()
        st.subheader("Q7: Skill Frequency Across Candidates")
        try:
            rows = db.query_skill_stats()
            if rows:
                df = pd.DataFrame(rows)
                st.bar_chart(df.set_index("skill")["candidate_count"])
        except Exception as e:
            st.error(str(e))


# ══════════════════════════════════════════════════════════════
# PAGE: TRANSACTIONS DEMO
# ══════════════════════════════════════════════════════════════
elif page == "🔄 Transactions Demo":
    st.title("🔄 Transaction & Concurrency Control Demo")
    st.markdown("Demonstrates Chapter 5: TCL commands, SAVEPOINTs, ROLLBACKs, and locking.")

    st.subheader("Transaction 1: SAVEPOINT + ROLLBACK (Application + Screening)")
    st.code("""BEGIN;
INSERT INTO applications (...) VALUES (...);
SAVEPOINT after_application;
INSERT INTO screening_results (..., score=999, ...) -- invalid!
ROLLBACK TO SAVEPOINT after_application;           -- undo invalid
INSERT INTO screening_results (..., score=78.0, ...) -- valid
COMMIT;""", language="sql")

    try:
        candidates = db.get_all_candidates()
        jobs       = db.get_all_jobs()
        cand_map   = {f"[{c['candidate_id']}] {c['name']}": c["candidate_id"] for c in candidates}
        job_map    = {f"[{j['job_id']}] {j['job_title']}": j["job_id"]        for j in jobs}

        col1, col2 = st.columns(2)
        sel_cand   = col1.selectbox("Candidate", list(cand_map.keys()), key="t1_cand")
        sel_job    = col2.selectbox("Job",        list(job_map.keys()),  key="t1_job")
        apply_date = st.date_input("Date", value=date.today(), key="t1_date")

        if st.button("▶️ Run Transaction 1", type="primary"):
            try:
                log = db.transaction_demo_savepoint(
                    cand_map[sel_cand], job_map[sel_job], str(apply_date)
                )
                st.code(log)
            except Exception as e:
                st.error(f"Error: {e}")
    except Exception as e:
        st.error(f"Error: {e}")

    st.divider()

    st.subheader("Transaction 3: Batch Insert with Full ROLLBACK on Error")
    st.code("""BEGIN;
INSERT INTO jobs (...) VALUES ('Temp Role', 0);  -- success
INSERT INTO jobs (...) VALUES ('Temp Role', 0);  -- duplicate title → error
ROLLBACK; -- entire batch undone""", language="sql")

    if st.button("▶️ Run Transaction 3 (Demonstrates Rollback)", type="secondary"):
        try:
            log = db.transaction_demo_batch_rollback()
            st.code(log)
        except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    st.subheader("Concurrency Control: Row-Level Locking")
    st.code("""-- Recruiter 1 (acquires row-level lock)
BEGIN;
SELECT * FROM screening_results WHERE application_id = 1 FOR UPDATE;
UPDATE screening_results SET score = 85.0 WHERE application_id = 1;
COMMIT; -- releases lock
-- Recruiter 2 waits until lock is released""", language="sql")
    st.info("Row-level locking prevents lost updates when multiple recruiters screen simultaneously. "
            "This is automatically applied in `update_screening_result()` in `database.py`.")

    st.divider()

    st.subheader("ACID Properties Summary")
    data = {
        "Property":    ["Atomicity",    "Consistency",    "Isolation",         "Durability"],
        "Description": [
            "All steps in a transaction succeed or the entire transaction is rolled back.",
            "Foreign keys, CHECK constraints, and triggers keep DB in a valid state.",
            "SELECT FOR UPDATE prevents dirty reads / lost updates between concurrent sessions.",
            "COMMIT persists changes to Supabase's managed PostgreSQL even after crashes.",
        ],
        "Implementation in Project": [
            "BEGIN / COMMIT / ROLLBACK in database.py",
            "NOT NULL, UNIQUE, CHECK, FK constraints in setup_db.sql",
            "SELECT ... FOR UPDATE in update_screening_result()",
            "Supabase managed PostgreSQL (WAL-based)",
        ],
    }
    st.dataframe(pd.DataFrame(data), use_container_width=True)
