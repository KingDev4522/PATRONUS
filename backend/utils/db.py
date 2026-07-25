import sqlite3
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data')
DB_PATH = os.path.join(DATA_DIR, 'patronus.db')

def get_db_connection():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Jobs Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        module_type INTEGER,
        status TEXT,
        created_at TIMESTAMP,
        file_hash TEXT,
        file_path TEXT,
        error_log TEXT
    )
    ''')
    
    # Image Results Table (Module 2)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS image_results (
        job_id TEXT PRIMARY KEY REFERENCES jobs(id),
        file_hash TEXT,
        image_category TEXT,       -- Gemini's dynamic categorization
        ela_grid_json TEXT,        -- 5x5 array of ELA pixel anomalies
        semantic_findings_json TEXT, -- Gemini's 5x5 quadrant findings
        ela_score REAL,            -- Score 1: Splicing Threat
        dct_score REAL,            -- Score 2: Morphing Threat
        diffusion_score REAL,      -- Score 3: Generative Threat
        deepfake_score REAL,       -- Score 4: Spatial Face Threat
        gemini_score REAL,         -- Score 5: Semantic Threat
        verdict TEXT,              -- AUTHENTIC / INCONCLUSIVE / SYNTHETIC
        final_reasoning TEXT,      -- The Grand Arbiter dynamic paragraph
        exif_json TEXT,            
        created_at TIMESTAMP
    )
    ''')
    
    # Text Results Table (Module 3)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS text_results (
        job_id TEXT PRIMARY KEY REFERENCES jobs(id),
        file_hash TEXT,
        input_type TEXT,
        body_text TEXT,
        perplexity REAL,
        burstiness REAL,
        boilerplate_score REAL,
        local_confidence REAL,
        gemini_confidence REAL,
        fused_confidence REAL,
        deception_score REAL,
        verdict TEXT,
        gemini_findings_json TEXT,
        email_headers_json TEXT,
        created_at TIMESTAMP
    )
    ''')
    
    # Text Token Flags Table (Module 3)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS text_token_flags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT REFERENCES jobs(id),
        char_start INTEGER,
        char_end INTEGER,
        flag_type TEXT,
        severity TEXT,
        explanation TEXT,
        color TEXT
    )
    ''')
    
    # Audio Results Table (Module 4)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS audio_results (
        job_id TEXT PRIMARY KEY REFERENCES jobs(id),
        file_hash TEXT,
        duration_ms REAL,
        sample_rate INTEGER,
        spectral_flux REAL,
        formant_discrepancy REAL,
        silence_ratio REAL,
        local_confidence REAL,
        gemini_confidence REAL,
        fused_confidence REAL,
        verdict TEXT,
        gemini_findings_json TEXT,
        created_at TIMESTAMP
    )
    ''')
    
    # Audio Anomaly Windows (Module 4)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS audio_anomaly_windows (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT REFERENCES jobs(id),
        start_ms REAL,
        end_ms REAL,
        anomaly_type TEXT,
        confidence REAL,
        color TEXT
    )
    ''')

    # Video Results Table (Module 1)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS video_results (
        job_id TEXT PRIMARY KEY REFERENCES jobs(id),
        file_hash TEXT,
        duration_ms REAL,
        fps_extracted REAL,
        total_frames INTEGER,
        audio_available INTEGER,
        visual_confidence REAL,
        audio_confidence REAL,
        gemini_confidence REAL,
        fused_confidence REAL,
        verdict TEXT,
        gemini_findings_json TEXT,
        created_at TIMESTAMP
    )
    ''')
    
    # Video Frames Table (Module 1)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS video_frames (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT REFERENCES jobs(id),
        frame_index INTEGER,
        timestamp_ms REAL,
        bbox_x REAL,
        bbox_y REAL,
        bbox_w REAL,
        bbox_h REAL,
        face_detected INTEGER,
        confidence REAL,
        face_score REAL,
        scene_score REAL,
        heatmap_json TEXT
    )
    ''')

    # Document Results Table (Module 5)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS documents (
        job_id TEXT PRIMARY KEY REFERENCES jobs(id),
        file_hash TEXT,
        file_type TEXT,
        page_count INTEGER,
        text_layer_hash TEXT,
        local_confidence REAL,
        gemini_confidence REAL,
        fused_confidence REAL,
        verdict TEXT,
        gemini_reasoning TEXT,
        gemini_findings_json TEXT,
        ela_score REAL,
        ela_anomalies_json TEXT,
        created_at TIMESTAMP
    )
    ''')

    # Document Asset Checks (Module 5)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS doc_asset_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT REFERENCES jobs(id),
        asset_index INTEGER,
        page_number INTEGER,
        width INTEGER,
        height INTEGER,
        dct_score REAL,
        is_pasted INTEGER
    )
    ''')

    # Document Math Discrepancies (Module 5)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS doc_math_discrepancies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT REFERENCES jobs(id),
        page INTEGER,
        location TEXT,
        expected_value TEXT,
        found_value TEXT,
        severity TEXT
    )
    ''')

    # Document Layout Anomalies (Module 5)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS doc_layout_anomalies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT REFERENCES jobs(id),
        page INTEGER,
        description TEXT,
        severity TEXT
    )
    ''')

    # Safe migration for Module 5 Document NLP metrics
    for col_sql in [
        "ALTER TABLE documents ADD COLUMN nlp_perplexity REAL",
        "ALTER TABLE documents ADD COLUMN nlp_burstiness REAL",
    ]:
        try:
            cursor.execute(col_sql)
        except Exception:
            pass  # Column already exists, safe to ignore

    conn.commit()
    conn.close()

def mark_orphaned_jobs_failed():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE jobs SET status = ?, error_log = ? WHERE status = ?",
        ('FAILED', 'Server restarted during processing', 'RUNNING')
    )
    conn.commit()
    conn.close()

# Initialize DB on import
init_db()
