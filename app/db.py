"""Database access for the Reading Log.

Everything in this project talks to MySQL through raw SQL written by hand and
executed with *bound parameters* (SQLAlchemy's text() with :named params).
There is deliberately no ORM: the assignment is graded on SQL, and writing the
queries out means we can explain exactly what the database is asked to do.

Bound parameters are also the SQL-injection answer for Stage 3. User input is
never pasted into a query string; it is sent to the server separately from the
statement, so it can only ever be read as a value, never as SQL.
"""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Credentials live in .env (gitignored) so they are not committed.
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

_URL = (
    f"mysql+pymysql://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}"
    f"@{os.environ['DB_HOST']}:{os.environ['DB_PORT']}/{os.environ['DB_NAME']}"
    "?charset=utf8mb4"
)

# pool_pre_ping re-checks a pooled connection before use, so a connection that
# went stale (e.g. the server was restarted) is replaced instead of erroring.
engine = create_engine(_URL, pool_pre_ping=True, future=True)


def query(sql, **params):
    """Run a SELECT and return all rows as a list of dict-like mappings."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params).mappings().all()


def query_one(sql, **params):
    """Run a SELECT expected to match at most one row. Returns None if no match."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params).mappings().first()
