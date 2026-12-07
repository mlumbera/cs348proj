"""Database access for the Reading Log.

Everything in this project talks to MySQL through raw SQL written by hand and
executed with *bound parameters* (SQLAlchemy's text() with :named params).
There is deliberately no ORM: the assignment is graded on SQL, and writing the
queries out means we can explain exactly what the database is asked to do.

Bound parameters are also the SQL-injection answer for Stage 3. Our code never
pastes user input into a query string; it passes the values separately, and
the PyMySQL driver escapes each one and inserts it as a quoted literal. So the
input can only ever be read as a value, never as SQL. (This is driver-side
escaping, not a server-side PREPARE -- see docs/stage3-design.md section 2.)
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
#
# isolation_level: REPEATABLE READ is InnoDB's default, but we set it here so
# the choice is written in our code rather than inherited from whatever the
# server happens to be configured with. Why this level:
#   * Every read inside one transaction sees the same snapshot of the data,
#     which the report relies on (see report.run_report).
#   * It prevents dirty reads and non-repeatable reads. InnoDB's next-key
#     locks also block phantoms for locking reads (UPDATE/DELETE).
#   * SERIALIZABLE would add shared locks to every plain SELECT, so a user
#     running a report could block someone saving a book -- more blocking for
#     no benefit in this app.
engine = create_engine(
    _URL,
    pool_pre_ping=True,
    isolation_level="REPEATABLE READ",
    future=True,
)


def query(sql, **params):
    """Run a SELECT and return all rows as a list of dict-like mappings."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params).mappings().all()


def query_one(sql, **params):
    """Run a SELECT expected to match at most one row. Returns None if no match."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params).mappings().first()
