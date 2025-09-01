import sqlite3
from typing import Optional
from backend.models.inference import Inference

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS inferences (
    id TEXT PRIMARY KEY,
    data TEXT NOT NULL
)
"""

class InferenceRepository:
    def __init__(self, db_path: str = "inferences.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute(CREATE_SQL)
        self.conn.commit()

    def save(self, inf: Inference):
        data = inf.to_json()
        self.conn.execute(
            "INSERT OR REPLACE INTO inferences (id, data) VALUES (?, ?)",
            (inf.id, data)
        )
        self.conn.commit()

    def get(self, job_id: str) -> Optional[Inference]:
        cur = self.conn.execute("SELECT data FROM inferences WHERE id=?", (job_id,))
        row = cur.fetchone()
        if row:
            return Inference.from_json(row[0])
        return None

    def update(self, inf: Inference):
        return self.save(inf)

    def exists(self, job_id: str) -> bool:
        cur = self.conn.execute("SELECT 1 FROM inferences WHERE id=? LIMIT 1", (job_id,))
        return cur.fetchone() is not None
