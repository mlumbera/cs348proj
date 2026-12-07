# Reading Log — CS348 Semester Project

A small web app for logging books you have finished and reporting on your
reading. Built for CS348 (Purdue, Fall 2026).

- **Requirement 1** — `/books`: list, add, edit and delete books.
- **Requirement 2** — `/report`: filter by finish-date range, rating range,
  genre, author and format, and see the matching books with COUNT, total pages,
  average rating and average pages.

Write-ups:
- Stage 2 (database design, code walkthrough): [`docs/stage2-design.md`](docs/stage2-design.md)
- Stage 3 (SQL injection, indexes, transactions and isolation, changes since
  Stage 2): [`docs/stage3-design.md`](docs/stage3-design.md)
- AI Usage: [below](#ai-usage)

## Stack

Python 3.12 · Flask · MySQL 9.4 (InnoDB) · SQLAlchemy Core with hand-written
parameterized SQL (no ORM) · PyMySQL driver.

## Layout

```
app/
  app.py        Flask routes; form validation
  db.py         engine + query helpers (connection details from .env)
  lookups.py    the queries that build every drop-down and check-box list
  books.py      Requirement 1 — SQL for list / insert / update / delete
  report.py     Requirement 2 — filter assembly and the report queries
  templates/    base.html, books.html, report.html
db/
  schema.sql    DDL for the five tables
  indexes.sql   Stage 3 secondary indexes, each tied to the query it supports
  seed.sql      8 genres, 4 formats, 25 authors, 37 books
docs/           assignment specs and the Stage 2 write-up
```

## Running it

MySQL for this project is a local, user-owned install under
`../mysql-local` — no Homebrew and no admin rights. It listens on 127.0.0.1 only.

```sh
# 1. start the database
../mysql-local/start.sh

# 2. run the app
cd app && ../venv/bin/python app.py
# -> http://127.0.0.1:5000/

# stop the database when you are done
../mysql-local/stop.sh
```

A MySQL shell, for showing queries during the demo:

```sh
../mysql-local/bin/mysql --defaults-file=../mysql-local/my.cnf -u root reading_log
```

## Rebuilding the database from scratch

```sh
M=../mysql-local
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/schema.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/indexes.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/seed.sql
```

## Configuration

`.env` in the project root (gitignored) holds the connection details:

```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=reading_log
DB_USER=reading_app
DB_PASSWORD=...
```

The app connects as `reading_app`, which is granted only SELECT, INSERT, UPDATE
and DELETE on `reading_log` — no schema-changing rights. Loading `schema.sql`
is done as `root`.

## Python dependencies

```sh
python3.12 -m venv venv
venv/bin/pip install -r requirements.txt
```

## AI Usage

*Required by the CS348 AI Acceptable Use Policy.*

**Tool used:** Claude Code (Anthropic's AI coding assistant, run in the
terminal against this repository).

**What it assisted with:**
- Setting up the environment: installing MySQL from the official tarball when
  Homebrew was broken on this machine, and wiring Flask to MySQL via `.env`.
- Drafting the schema (`db/schema.sql`) from a design I chose and approved:
  five tables, the BookAuthors many-to-many, CASCADE vs RESTRICT choices.
- Generating the sample data in `db/seed.sql`.
- Writing the SQL and Flask code for the Books page (Requirement 1), the report
  (Requirement 2) and the lookup queries that build the drop-downs.
- Stage 3: proposing the two indexes in `db/indexes.sql` and checking them with
  `EXPLAIN`; spotting that the report's two queries ran on separate
  connections and moving them into one REPEATABLE READ transaction; adding
  date validation to the forms.
- Drafting the design write-ups and demo scripts in `docs/`.

**How I verified and changed the output:**
<!-- STUDENT: write this part yourself, in your own words. Things worth covering:
     - which design decisions you made or changed (the app idea, the schema,
       the filters, anything you pushed back on or asked to be redone)
     - how you tested: clicking through add/edit/delete, comparing report
       totals against your own SELECTs in the MySQL shell, the EXPLAIN output
     - what you checked against official docs (MySQL isolation levels / InnoDB
       locking, SQLAlchemy text() and bound parameters, Flask)
     - anything you rewrote or understood differently after reading it -->
