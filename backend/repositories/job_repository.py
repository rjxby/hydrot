import sqlite3
from typing import Optional
from backend.models.job import Job

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    data TEXT NOT NULL
)
"""

class JobRepository:
    def __init__(self, db_path: str = "jobs.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute(CREATE_SQL)
        self.conn.commit()

    def save(self, job: Job):
        data = job.to_json()
        self.conn.execute(
            "INSERT OR REPLACE INTO jobs (id, data) VALUES (?, ?)",
            (job.id, data)
        )
        self.conn.commit()

    def get(self, job_id: str) -> Optional[Job]:
        cur = self.conn.execute("SELECT data FROM jobs WHERE id=?", (job_id,))
        row = cur.fetchone()
        if row:
            return Job.from_json(row[0])
        return None