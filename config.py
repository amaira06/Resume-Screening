# config.py
# ============================================================
# Supabase Configuration
# Replace with your actual Supabase project credentials
# ============================================================

SUPABASE_URL = "https://ybahyurbngvrmzpwejmw.supabase.co"
SUPABASE_KEY = "sb_publishable_Kyr4bWVnyL0LomTX1P8krA_zSTpy5RZ"

# Optional: Direct PostgreSQL connection string (for psycopg2 / SQLAlchemy)
# Found in: Supabase Dashboard → Project Settings → Database → Connection String (Python)
DATABASE_URL = (
    "postgresql://postgres:DevanshAmaira@db.ybahyurbngvrmzpwejmw.supabase.co:5432/postgres"
)

# App Settings
APP_TITLE        = "AI Resume Screening System"
SHORTLIST_CUTOFF = 70.0   # Score threshold for shortlisting
SKILL_WEIGHT     = 0.60   # 60% of score from skill match
EXP_WEIGHT       = 0.40   # 40% of score from experience match
