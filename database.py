
import sqlite3

DB_NAME = "database.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def create_table():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT,
            company TEXT,
            salary TEXT,
            qualification TEXT,
            job_type TEXT,
            placement_status TEXT,
            application_status TEXT,
            location TEXT,
            job_city TEXT,
            skills TEXT,
            additional_requirements TEXT,
            deadline TEXT,
            job_url TEXT,
            pdf_url TEXT,
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

    print("Jobs table created successfully!")


def save_job(job):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO jobs (
            job_id,
            title,
            company,
            salary,
            qualification,
            job_type,
            placement_status,
            application_status,
            location,
            job_city,
            skills,
            additional_requirements,
            deadline,
            job_url,
            pdf_url
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        job.get("job_id"),
        job.get("title"),
        job.get("company"),
        job.get("salary"),
        job.get("qualification"),
        job.get("job_type"),
        job.get("placement_status"),
        job.get("application_status"),
        job.get("location"),
        job.get("job_city"),
        ", ".join(job.get("skills", [])),
        job.get("additional_requirements"),
        job.get("deadline"),
        job.get("job_url"),
        job.get("pdf_url")
    ))

    is_new = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return is_new


def get_new_jobs(jobs):

    new_jobs = []

    for job in jobs:

        if save_job(job):
            new_jobs.append(job)

    return new_jobs


def get_total_jobs():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM jobs")

    total = cursor.fetchone()[0]

    conn.close()

    return total
