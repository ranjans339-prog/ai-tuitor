import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).with_name("learning.db")


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize() -> None:
    with connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS learners (
                username TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER,
                grade TEXT,
                goal TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                question TEXT NOT NULL,
                student_answer TEXT NOT NULL,
                score REAL NOT NULL,
                feedback TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def save_profile(username: str, name: str, age: int | None, grade: str, goal: str) -> None:
    with connect() as connection:
        connection.execute(
            """
            INSERT INTO learners (username, name, age, grade, goal)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                name=excluded.name,
                age=excluded.age,
                grade=excluded.grade,
                goal=excluded.goal,
                updated_at=CURRENT_TIMESTAMP
            """,
            (username, name, age, grade, goal),
        )


def get_profile(username: str) -> dict | None:
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM learners WHERE username=?", (username,)
        ).fetchone()
        return dict(row) if row else None


def save_attempt(
    username: str,
    subject: str,
    topic: str,
    question: str,
    student_answer: str,
    score: float,
    feedback: str,
) -> None:
    with connect() as connection:
        connection.execute(
            """
            INSERT INTO attempts
                (username, subject, topic, question, student_answer, score, feedback)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (username, subject, topic, question, student_answer, score, feedback),
        )


def list_attempts(username: str) -> list[dict]:
    with connect() as connection:
        return [
            dict(row)
            for row in connection.execute(
                """
                SELECT * FROM attempts
                WHERE username=?
                ORDER BY created_at DESC
                """,
                (username,),
            )
        ]
