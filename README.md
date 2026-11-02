# Reading Log — CS348 Semester Project

A small web app for logging books you have finished and reporting on your
reading. Built for CS348 (Purdue, Fall 2026).

- **Requirement 1** — `/books`: list, add, edit and delete books.
- **Requirement 2** — `/report`: filter by finish-date range, rating range,
  genre, author and format, and see the matching books with COUNT, total pages,
  average rating and average pages.

Stage 2 write-up (database design, code walkthrough, demo script):
[`docs/stage2-design.md`](docs/stage2-design.md).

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
