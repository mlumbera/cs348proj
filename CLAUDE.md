# CS348 Project — Reading Log

## Assignment
Database-backed web app for CS348 (Purdue, Fall 2026). Reference files in `docs/`:
- `docs/Stage1_Fall2026.docx` — Stage 1 spec (the two requirements, sample app)
- `docs/ProjectStage2_3.pdf` (+ `.txt` text copy) — Stage 2/3 deliverables, rubrics, AI usage policy, FAQ
- `docs/ed-answers.md` (+ two `ed-*.png` screenshots) — staff answers on Ed about project scope
- **Stage 2 due 11/11/2026**: DB design (tables, PKs, FKs — no ERD needed) + 5–15 min demo of Req 1 and Req 2.
- **Stage 3 due 12/11/2026**: demo of SQL injection protection, indexes (with the queries they support), transactions + isolation levels, and an "AI Usage" section.
- Grading focuses on backend/SQL. UI can be minimal but usable.
- Ed answers from staff: ~5 tables with 2–5 attributes each is enough. Web app preferred. Extra credit needs app + DB hosted on a cloud provider.

## Working style
- The student reviews everything and contributes. Build in small steps and explain each piece so they can discuss the code in the demo.
- Must be able to explain all code/design choices (course AI policy).

## Stack
- Python 3.12 + Flask, **MySQL** (switched from SQLite), driver PyMySQL (+ `cryptography` for MySQL 8 auth).
- Use **raw parameterized SQL** via SQLAlchemy `text()` with bound params — no ORM models. (This is the Stage 3 SQL-injection answer.)
- DB credentials come from a `.env` file (gitignored). DB name `reading_log`, app user `reading_app`@localhost.
- Run: `cd app && ../venv/bin/python app.py` → http://127.0.0.1:5000/

## Agreed schema (approved by student)
```
Genres      (genre_id PK, name UNIQUE)
Formats     (format_id PK, name UNIQUE)          -- hardcover, paperback, ebook, audiobook
Authors     (author_id PK, name, country)
Books       (book_id PK, title, pages, date_finished, rating 1–5,
             genre_id FK -> Genres, format_id FK -> Formats)
BookAuthors (book_id FK -> Books, author_id FK -> Authors, PK(book_id, author_id))
```
- Deleting a Book cascades to BookAuthors. Genres/Formats are RESTRICT (can't delete while in use).
- Each Books row = one book the user has read.

## Features
- **Req 1 (Books page)**: list + add/edit/delete a book. Genre & format = dropdowns, authors = checkboxes (writes BookAuthors).
- **Req 2 (Report page)**: filters = date_finished range, rating range, genre dropdown, author dropdown, format checkboxes. Shows matching books + COUNT, total pages, AVG rating, AVG pages. Demo: run report, edit data on Books page, run report again.
- **Dynamic UI**: every dropdown/checkbox list is built from a SELECT on Genres/Formats/Authors. Never hard-coded. Keep these queries in one clearly visible spot (shown in demo).

## Plan / progress
- [x] Stage 1 done (Flask hello world).
- [x] App idea + schema chosen (above).
- [x] MySQL installed. Homebrew is broken on this machine (unsupported macOS 27
      + no git), so MySQL 9.4 was installed from the official arm64 tarball into
      `/Users/yomj/dev/mysql-local` — user-owned, no admin rights, bound to
      127.0.0.1. Start/stop with `../mysql-local/start.sh` / `stop.sh`.
- [x] `db/schema.sql` (5 tables, PKs, FKs, CHECKs) + `db/seed.sql`
      (8 genres, 4 formats, 25 authors, 37 books).
- [x] Flask wired to MySQL via `.env`; placeholder `Student` model and the old
      SQLite files removed; Flask-SQLAlchemy uninstalled; `.gitignore` updated.
- [x] Req 1 Books CRUD page (`/books`) — tested end to end, including a
      two-author insert, an edit that swaps authors, and a delete that cascades.
- [x] Req 2 report page (`/report`) — all six filters tested individually and
      combined; before/after totals verified against a delete.
- [x] Design summary + demo script: `docs/stage2-design.md`. Setup: `README.md`.
- [x] Git restored; repo pushed to GitHub (`origin` = mlumbera/cs348proj).
- [ ] Record the Stage 2 demo (script is section 6 of `docs/stage2-design.md`).
- [x] Stage 3 code: `db/indexes.sql` (Books.date_finished, Authors(name,country)
      — applied to the live DB); REPEATABLE READ set explicitly in `db.py`;
      report's two queries in one transaction; `_as_date` validation in `app.py`.
- [x] Stage 3 write-up `docs/stage3-design.md` + demo script
      `docs/stage3-demo-script.md` (all numbers in it verified against the DB).
- [x] README → AI Usage "How I verified" filled in from the student's own
      answers (chose app/schema, manual browser testing, own SQL/EXPLAIN
      checks, read official docs, had Stage 2 demo script cut 12→7 min).
      Only write what the student confirms they did.
- [ ] **Student to do:** record the Stage 3 demo, submit with the GitHub link
      by 12/11/2026.
- Note: PyMySQL does driver-side escaping, NOT server-side prepared statements
  — keep the docs worded that way.

## Environment notes
- MySQL lives at `/Users/yomj/dev/mysql-local` (outside the repo, ~1.5 GB).
  Config `my.cnf`, data in `data/`, error log `mysqld.err`.
- App DB user `reading_app` has DML rights only; `root` (no password, localhost
  only) is used for DDL.
- Homebrew at `/opt/homebrew` and `/usr/local` are both non-functional.
