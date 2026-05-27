-- ============================================================
-- AI RESUME SCREENING SYSTEM - DATABASE SETUP (Supabase/PostgreSQL)
-- 21CSC205P Database Management Systems
-- ============================================================

-- ============================================================
-- CHAPTER 2: TABLE CREATION (DDL) - Final 5NF Normalized Schema
-- ============================================================

-- Drop existing tables (cascade to handle FK dependencies)
DROP TABLE IF EXISTS screening_results CASCADE;
DROP TABLE IF EXISTS applications CASCADE;
DROP TABLE IF EXISTS candidate_skills CASCADE;
DROP TABLE IF EXISTS job_skills CASCADE;
DROP TABLE IF EXISTS jobs CASCADE;
DROP TABLE IF EXISTS candidates CASCADE;
DROP TABLE IF EXISTS recruiters CASCADE;
DROP TABLE IF EXISTS audit_log CASCADE;

-- -------------------------------------------------------
-- Candidate Table (BCNF Compliant)
-- Attributes: candidate_id (PK), name, email (UNIQUE), phone, experience, education
-- -------------------------------------------------------
CREATE TABLE candidates (
    candidate_id  SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(100) UNIQUE NOT NULL,
    phone         VARCHAR(15)  NOT NULL,
    experience    INT          CHECK (experience >= 0) DEFAULT 0,
    education     VARCHAR(100)
);

-- -------------------------------------------------------
-- Job Table
-- -------------------------------------------------------
CREATE TABLE jobs (
    job_id         SERIAL PRIMARY KEY,
    job_title      VARCHAR(100) NOT NULL,
    min_experience INT          DEFAULT 0
);

-- -------------------------------------------------------
-- JobSkill Table  (1NF: atomic skills, one per row)
-- Eliminates multi-valued attribute in Job.RequiredSkills
-- -------------------------------------------------------
CREATE TABLE job_skills (
    id      SERIAL PRIMARY KEY,
    job_id  INT NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    skill   VARCHAR(50) NOT NULL
);

-- -------------------------------------------------------
-- Candidate Skills Table (4NF: separates independent multi-valued facts)
-- -------------------------------------------------------
CREATE TABLE candidate_skills (
    id           SERIAL PRIMARY KEY,
    candidate_id INT NOT NULL REFERENCES candidates(candidate_id) ON DELETE CASCADE,
    skill        VARCHAR(50) NOT NULL
);

-- -------------------------------------------------------
-- Application Table (3NF: no transitive deps; FK to candidate + job)
-- -------------------------------------------------------
CREATE TABLE applications (
    application_id SERIAL PRIMARY KEY,
    candidate_id   INT  NOT NULL REFERENCES candidates(candidate_id) ON DELETE CASCADE,
    job_id         INT  NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    apply_date     DATE NOT NULL DEFAULT CURRENT_DATE,
    status         VARCHAR(30) NOT NULL DEFAULT 'Pending'
                       CHECK (status IN ('Pending','Under Review','Shortlisted','Rejected','Hired'))
);

-- -------------------------------------------------------
-- Screening_Result Table (3NF: Score/Feedback depend on result, not on application directly)
-- -------------------------------------------------------
CREATE TABLE screening_results (
    result_id      SERIAL PRIMARY KEY,
    application_id INT           NOT NULL UNIQUE REFERENCES applications(application_id) ON DELETE CASCADE,
    score          DECIMAL(5,2)  CHECK (score >= 0 AND score <= 100),
    shortlisted    BOOLEAN       NOT NULL DEFAULT FALSE,
    feedback       TEXT
);

-- -------------------------------------------------------
-- Recruiter Table
-- -------------------------------------------------------
CREATE TABLE recruiters (
    recruiter_id SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(100) UNIQUE NOT NULL
);

-- -------------------------------------------------------
-- Audit Log Table (for concurrency/recovery tracking)
-- -------------------------------------------------------
CREATE TABLE audit_log (
    log_id       SERIAL PRIMARY KEY,
    table_name   VARCHAR(50),
    operation    VARCHAR(10),
    record_id    INT,
    changed_at   TIMESTAMP DEFAULT NOW(),
    changed_by   VARCHAR(100)
);


-- ============================================================
-- CHAPTER 3: VIEWS
-- ============================================================

-- View: High Scorers (score > 80)
CREATE OR REPLACE VIEW high_scorer_view AS
    SELECT c.name, c.email, j.job_title, a.apply_date,
           r.score, r.shortlisted, r.feedback
    FROM   candidates c
    JOIN   applications a    ON c.candidate_id   = a.candidate_id
    JOIN   jobs         j    ON a.job_id          = j.job_id
    JOIN   screening_results r ON a.application_id = r.application_id
    WHERE  r.score > 80;

-- View: Full Application Report (Candidate + Job + Status + Score)
CREATE OR REPLACE VIEW application_report_view AS
    SELECT c.candidate_id, c.name, c.email, c.experience,
           j.job_title, j.min_experience,
           a.application_id, a.apply_date, a.status,
           COALESCE(r.score, 0)        AS score,
           COALESCE(r.shortlisted, FALSE) AS shortlisted,
           r.feedback
    FROM   candidates c
    JOIN   applications      a ON c.candidate_id   = a.candidate_id
    JOIN   jobs              j ON a.job_id          = j.job_id
    LEFT   JOIN screening_results r ON a.application_id = r.application_id;

-- View: Pending Applications
CREATE OR REPLACE VIEW pending_applications_view AS
    SELECT c.name AS candidate_name, c.email, j.job_title, a.apply_date, a.status
    FROM   candidates c
    JOIN   applications a ON c.candidate_id = a.candidate_id
    JOIN   jobs         j ON a.job_id        = j.job_id
    WHERE  a.status = 'Pending';


-- ============================================================
-- CHAPTER 3: TRIGGERS (PostgreSQL PL/pgSQL)
-- ============================================================

-- Trigger 1: After inserting a Screening_Result → auto set Application status to 'Under Review'
CREATE OR REPLACE FUNCTION fn_after_screening_insert()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE applications
    SET    status = 'Under Review'
    WHERE  application_id = NEW.application_id;

    -- Also log to audit table
    INSERT INTO audit_log(table_name, operation, record_id, changed_by)
    VALUES ('screening_results', 'INSERT', NEW.result_id, 'SYSTEM_TRIGGER');

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS after_screening_insert ON screening_results;
CREATE TRIGGER after_screening_insert
AFTER INSERT ON screening_results
FOR EACH ROW EXECUTE FUNCTION fn_after_screening_insert();


-- Trigger 2: Auto-shortlist → if score >= 70 set shortlisted = TRUE and status = 'Shortlisted'
CREATE OR REPLACE FUNCTION fn_auto_shortlist()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.score >= 70 THEN
        NEW.shortlisted := TRUE;
        UPDATE applications SET status = 'Shortlisted' WHERE application_id = NEW.application_id;
    ELSE
        NEW.shortlisted := FALSE;
        UPDATE applications SET status = 'Rejected'    WHERE application_id = NEW.application_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS auto_shortlist_trigger ON screening_results;
CREATE TRIGGER auto_shortlist_trigger
BEFORE INSERT OR UPDATE ON screening_results
FOR EACH ROW EXECUTE FUNCTION fn_auto_shortlist();


-- ============================================================
-- CHAPTER 3: STORED FUNCTION — Notify Pending Candidates
-- (Equivalent of MySQL cursor-based procedure)
-- ============================================================
CREATE OR REPLACE FUNCTION fn_notify_pending()
RETURNS TABLE(notification TEXT) AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT c.name
        FROM   candidates c
        JOIN   applications a ON c.candidate_id = a.candidate_id
        WHERE  a.status = 'Pending'
    LOOP
        notification := 'Review required for: ' || rec.name;
        RETURN NEXT;
    END LOOP;
END;
$$ LANGUAGE plpgsql;


-- ============================================================
-- CHAPTER 2: SAMPLE DATA (DML INSERT)
-- ============================================================

-- Candidates
INSERT INTO candidates (name, email, phone, experience, education) VALUES
('Arun Kumar',    'arun@gmail.com',    '9876543210', 3, 'B.Tech'),
('Priya Sharma',  'priya@gmail.com',   '9123456780', 2, 'B.E'),
('Ravi Menon',    'ravi@gmail.com',    '9988776655', 5, 'M.Tech'),
('Sneha Patel',   'sneha@gmail.com',   '9012345678', 1, 'B.Sc'),
('Karan Singh',   'karan@gmail.com',   '9765432100', 4, 'B.Tech'),
('Divya Nair',    'divya@gmail.com',   '9871234560', 0, 'B.Tech'),
('Amit Joshi',    'amit@gmail.com',    '9654321890', 6, 'MBA'),
('Meera Reddy',   'meera@gmail.com',   '9543218760', 2, 'B.E');

-- Jobs
INSERT INTO jobs (job_title, min_experience) VALUES
('Software Developer',      2),
('Data Scientist',          3),
('Machine Learning Engineer',3),
('Database Administrator',  2),
('Frontend Developer',      1),
('DevOps Engineer',         3);

-- Job Skills (1NF: one skill per row)
INSERT INTO job_skills (job_id, skill) VALUES
(1,'Python'),(1,'SQL'),(1,'Java'),(1,'REST API'),
(2,'Python'),(2,'Machine Learning'),(2,'Statistics'),(2,'SQL'),
(3,'Python'),(3,'TensorFlow'),(3,'Deep Learning'),(3,'SQL'),
(4,'SQL'),(4,'PostgreSQL'),(4,'Database Design'),(4,'Backup & Recovery'),
(5,'HTML'),(5,'CSS'),(5,'JavaScript'),(5,'React'),
(6,'Docker'),(6,'Kubernetes'),(6,'Linux'),(6,'CI/CD');

-- Candidate Skills (4NF: normalized)
INSERT INTO candidate_skills (candidate_id, skill) VALUES
(1,'Python'),(1,'SQL'),(1,'Java'),(1,'REST API'),
(2,'Python'),(2,'Machine Learning'),(2,'Statistics'),
(3,'Python'),(3,'TensorFlow'),(3,'Deep Learning'),(3,'SQL'),(3,'Machine Learning'),
(4,'HTML'),(4,'CSS'),(4,'JavaScript'),
(5,'Python'),(5,'SQL'),(5,'Java'),(5,'Docker'),(5,'Kubernetes'),
(6,'Python'),(6,'Java'),
(7,'SQL'),(7,'PostgreSQL'),(7,'Database Design'),(7,'Backup & Recovery'),
(8,'Python'),(8,'Machine Learning'),(8,'SQL');

-- Applications
INSERT INTO applications (candidate_id, job_id, apply_date, status) VALUES
(1, 1, '2026-03-01', 'Pending'),
(2, 2, '2026-03-05', 'Pending'),
(3, 3, '2026-03-10', 'Pending'),
(4, 5, '2026-03-12', 'Pending'),
(5, 1, '2026-03-15', 'Pending'),
(6, 1, '2026-03-18', 'Pending'),
(7, 4, '2026-03-20', 'Pending'),
(8, 2, '2026-03-22', 'Pending');

-- Recruiters
INSERT INTO recruiters (name, email) VALUES
('Dr. Beaulah Jeyavathana', 'beaulah@srmist.edu.in'),
('HR Manager',              'hr@srmist.edu.in');


-- ============================================================
-- CHAPTER 5: SAMPLE TRANSACTIONS (for documentation purposes)
-- Supabase handles isolation; these run from the Python backend
-- ============================================================

/*
-- Transaction 1: Insert Application + Screening with Savepoint
BEGIN;
INSERT INTO applications (candidate_id, job_id, apply_date, status)
    VALUES (2, 1, '2026-04-10', 'Pending');
SAVEPOINT after_application;
INSERT INTO screening_results (application_id, score, feedback)
    VALUES (currval('applications_application_id_seq'), 82.5, 'Strong technical fit');
ROLLBACK TO SAVEPOINT after_application; -- simulate error
INSERT INTO screening_results (application_id, score, feedback)
    VALUES (currval('applications_application_id_seq'), 78.0, 'Needs more experience');
COMMIT;

-- Transaction 2: Update candidate experience + application status
BEGIN;
UPDATE candidates SET experience = experience + 1 WHERE candidate_id = 1;
SAVEPOINT exp_updated;
UPDATE applications SET status = 'Shortlisted' WHERE candidate_id = 1;
ROLLBACK TO SAVEPOINT exp_updated;
COMMIT;

-- Transaction 3: Row-level locking (Concurrency Control)
BEGIN;
SELECT * FROM screening_results WHERE application_id = 1 FOR UPDATE; -- row lock
UPDATE screening_results SET score = 85.0 WHERE application_id = 1;
COMMIT; -- releases lock

-- Transaction 4: Batch insert with rollback
BEGIN;
INSERT INTO applications (candidate_id, job_id, apply_date) VALUES (1, 2, NOW());
INSERT INTO applications (candidate_id, job_id, apply_date) VALUES (2, 3, NOW());
-- If any error:
ROLLBACK;

-- Transaction 5: Recruiter feedback update
BEGIN;
UPDATE screening_results
SET    feedback = 'Excellent communication skills', score = score + 5
WHERE  application_id = 1;
COMMIT;
*/


-- ============================================================
-- CHAPTER 3: COMPLEX QUERIES (for reference / testing)
-- ============================================================

-- Q1 Constraint check: Unique email verification
-- SELECT * FROM candidates WHERE email = 'arun@gmail.com';

-- Q2 Aggregate: Average experience
-- SELECT AVG(experience) AS average_experience FROM candidates;

-- Q3 Sets: UNION – candidates with >2 yrs exp OR applied for Software Developer
-- SELECT name FROM candidates WHERE experience > 2
-- UNION
-- SELECT c.name FROM candidates c
-- JOIN applications a ON c.candidate_id = a.candidate_id
-- JOIN jobs j ON a.job_id = j.job_id
-- WHERE j.job_title = 'Software Developer';

-- Q4 Subquery: Candidates who applied for above-average min-experience jobs
-- SELECT * FROM candidates WHERE candidate_id IN (
--     SELECT candidate_id FROM applications WHERE job_id IN (
--         SELECT job_id FROM jobs WHERE min_experience >= (SELECT AVG(min_experience) FROM jobs)
--     )
-- );

-- Q5 Join: Full report
-- SELECT c.name, j.job_title, a.status, a.apply_date
-- FROM candidates c
-- JOIN applications a ON c.candidate_id = a.candidate_id
-- JOIN jobs j ON a.job_id = j.job_id;

-- Q6 View usage
-- SELECT * FROM high_scorer_view;
-- SELECT * FROM pending_applications_view;
-- SELECT * FROM application_report_view;

-- Q7 Pending notifications (cursor equivalent)
-- SELECT * FROM fn_notify_pending();
