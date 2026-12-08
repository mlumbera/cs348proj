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
- **Design decisions were mine.** I chose the reading-log idea, and I reviewed
  and approved the five-table schema before any code was written: the
  BookAuthors many-to-many, CASCADE on BookAuthors versus RESTRICT on Genres and
  Formats, and which filters the report offers.
- **I tested the app by hand.** In the browser I added, edited and deleted
  books (including books with more than one author) and checked that the
  report's count, total pages and averages changed the way they should.
- **I checked the database directly.** I ran my own SELECTs in the MySQL shell
  to confirm the report's numbers, and ran EXPLAIN to confirm the indexes are
  actually used by the queries they are meant to support.
- **I checked against official documentation.** I read the MySQL/InnoDB
  documentation on isolation levels and indexes, and the SQLAlchemy and Flask
  docs for `text()` with bound parameters, rather than relying only on the AI's
  explanations.
- **I changed what it produced.** The first Stage 2 demo script was about 12
  minutes; I had it cut to about 7 and rewritten with exact, paste-ready MySQL
  commands so the demo would be reliable to record.
- **The AI corrected itself, too.** Its first write-up said query values are
  sent to MySQL separately from the statement. After checking the PyMySQL
  source it corrected this: PyMySQL escapes each value on the client
  side and does not use server-side prepared statements. The docs now say
  that, and it is a good example of why AI explanations need checking.
