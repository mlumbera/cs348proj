# Stage 3 Demo — Narration Script

**Target length:** about 5½ minutes (the allowed range is 5–10 — don't rush
below 5).
**Format:** screen recording with voice-over.

> Plain text is what you **say**. Blockquotes are what you **do** — don't read those aloud.
> Reword anything so it sounds like you. You need to be able to explain every line.

**Before you hit record:**

> - Start the database: `/Users/yomj/dev/mysql-local/start.sh`
> - Start the app: `cd /Users/yomj/dev/CS348-Project/app && ../venv/bin/python app.py`
> - Three windows, and practise switching between them:
>   1. Browser on `http://127.0.0.1:5000/books`
>   2. Editor with these tabs: `app/books.py`, `app/report.py`, `db/indexes.sql`, `app/db.py`, `README.md`
>   3. MySQL shell: `/Users/yomj/dev/mysql-local/bin/mysql --defaults-file=/Users/yomj/dev/mysql-local/my.cnf -u root reading_log`
> - Big editor font; in the MySQL shell, a font big enough that EXPLAIN tables are readable.
> - Run appendix block 1 to check the data is clean (37 books, Norwegian Wood rated 3).

---

## 1 · Introduction — 25 seconds

> Browser on the Books page.

I'm Michael Lumbera, and this is my Stage 3 demo for CS348: the Reading Log,
a Flask and MySQL app. Since Stage 2 the schema and pages are the same; I added
two indexes, set the isolation level explicitly, put the report's queries in
one transaction, and added date validation. I'll cover SQL injection, indexes,
transactions, and my AI usage.

---

## 2 · SQL injection — 1 minute 5 seconds

> Editor, `app/books.py`, scroll to `get_book`.

Every query is a fixed SQL string with named placeholders like `:book_id`, and
the values go in a separate dictionary. The PyMySQL driver escapes each value
and inserts it as one quoted literal — driver-side escaping, not a server-side
PREPARE, but either way input is read as a value, never as SQL.

> Editor, `app/report.py`, `build_filter`.

The report builds its WHERE clause at runtime, but every fragment is a literal
in the source and every user value goes into `params`. Even the format
placeholder names come from a loop counter.

> MySQL shell — appendix block 2.

If an app glued input into the query, `' OR '1'='1` would return every book.
Escaped, the way my app sends it, it finds nothing.

> Browser — add a book titled `'); DROP TABLE Books; --` (100 pages, any date,
> rating 3, any genre and format). Save. Then MySQL shell — appendix block 3.

Live, it's saved as an ordinary title, and all five tables are still here. On
top of that, the routes convert ids and dates to real types, and the app's
MySQL user can't drop or alter tables at all.

> Browser — delete the `DROP TABLE` book.

---

## 3 · Indexes — 1 minute 30 seconds

> Editor, `db/indexes.sql`, top comment block.

Some indexes come free: the UNIQUE names on Genres and Formats support those
drop-downs, and InnoDB indexes every foreign key, which covers the report's
genre, format and author filters.

> Scroll to index 1. Then MySQL shell — appendix block 4.

I added `Books(date_finished)` for the report's date-range filter. For summer
2025, MySQL does a range scan on the index and examines 6 rows instead of 37.
For a range covering every book it skips the index and scans — the optimizer
only uses it when it's selective, which is how the report is normally used.

> Editor, index 2. Then MySQL shell — appendix block 5.

I added `Authors(name, country)` for the author check-boxes and drop-down,
which load on every page. It was a full scan plus a sort; now it's "Using
index" — a covering index, since InnoDB also stores the primary key in it, so
the table is never read.

> Editor, bottom of `indexes.sql`.

I didn't index rating: with only five values, MySQL would scan anyway, and it
would just slow down inserts.

---

## 4 · Transactions and isolation — 1 minute 45 seconds

> Editor, `app/books.py`, `create_book`.

Saving a book writes Books and BookAuthors. `engine.begin()` makes that one
transaction — it all commits, or it all rolls back, so a book is never left
without its authors.

> Editor, `app/db.py`, `isolation_level`, then `app/report.py`, `run_report`.

I set REPEATABLE READ explicitly. The report runs two queries — rows and
totals — and they're now in one transaction, so both read the same snapshot
and always agree, even if someone edits a book in between. Let me show that.

> MySQL shell — appendix block 6, first two lines.

I've started a transaction: summer 2025 averages 4.33.

> Browser — edit **Norwegian Wood**, rating 3 → 5, save.

Another user changes a rating — and it didn't wait, because plain reads don't
lock rows.

> Block 6, third line.

Inside my transaction it's still 4.33 — same snapshot.

> Block 6, `COMMIT;` and the last SELECT.

After commit, a fresh snapshot: 4.67.

If two users edit the same book, InnoDB's row lock makes the second wait, and
then the last save wins — fine for a personal log; a version column would fix
it. READ COMMITTED would let the report's two queries disagree, and
SERIALIZABLE makes every SELECT take locks, so reports would block saves.

---

## 5 · AI Usage — 40 seconds

> Editor, `README.md`, scroll to **AI Usage**.

> **Say this in your own words from the README section:** the tool (Claude
> Code), what it helped with, and how you verified it — your own browser
> testing, your SELECTs and EXPLAINs, the official docs — plus one thing you
> changed (the Stage 2 script cut from 12 to 7 minutes).

---

## 6 · Close — 10 seconds

That's bound parameters, two targeted indexes, and REPEATABLE READ
transactions. The code is at github.com/mlumbera/cs348proj. Thanks.

---

## Afterwards

> - Put Norwegian Wood back to 3 (appendix block 7), then check block 1: **37
>   books**, rating **3**.
> - Confirm the recording captured audio before submitting.

---

## Appendix — every MySQL command, in order

Open the shell once before recording and leave it open:

```sh
/Users/yomj/dev/mysql-local/bin/mysql --defaults-file=/Users/yomj/dev/mysql-local/my.cnf -u root reading_log
```

**1 · Before recording — the data is clean**

```sql
SELECT COUNT(*) AS books FROM Books;
SELECT title, rating FROM Books WHERE title = 'Norwegian Wood';
```
Expect **37** and **3**.

**2 · §2, string-gluing vs. what the app sends**

```sql
SELECT COUNT(*) FROM Books WHERE title = '' OR '1'='1';
SELECT COUNT(*) FROM Books WHERE title = '\' OR \'1\'=\'1';
```
**37**, then **0**.

**3 · §2, after adding the `DROP TABLE` book**

```sql
SELECT book_id, title FROM Books WHERE title LIKE '%DROP TABLE%';
SHOW TABLES;
```

**4 · §3, date range — narrow, then everything**

```sql
EXPLAIN SELECT COUNT(*), SUM(pages) FROM Books b
WHERE b.date_finished >= '2025-06-01' AND b.date_finished <= '2025-08-31';

EXPLAIN SELECT COUNT(*), SUM(pages) FROM Books b
WHERE b.date_finished >= '2025-01-01' AND b.date_finished <= '2026-12-31';
```
First: `type = range`, `key = idx_books_date_finished`, `rows = 6`. Second: `type = ALL`.

**5 · §3, the author list**

```sql
EXPLAIN SELECT author_id, name, country FROM Authors ORDER BY name;
```
`key = idx_authors_name_country`, `Extra = Using index`.

**6 · §4, snapshot (edit Norwegian Wood in the browser between lines 2 and 3)**

```sql
START TRANSACTION;
SELECT COUNT(*), AVG(rating) FROM Books WHERE date_finished BETWEEN '2025-06-01' AND '2025-08-31';
-- (browser: Norwegian Wood 3 -> 5)
SELECT COUNT(*), AVG(rating) FROM Books WHERE date_finished BETWEEN '2025-06-01' AND '2025-08-31';
COMMIT;
SELECT COUNT(*), AVG(rating) FROM Books WHERE date_finished BETWEEN '2025-06-01' AND '2025-08-31';
```
**6 / 4.3333**, again **4.3333**, then **4.6667** after COMMIT.

**7 · Afterwards — put the rating back**

```sql
UPDATE Books SET rating = 3 WHERE title = 'Norwegian Wood';
```

**8 · Full reset, only if a rehearsal left the data messy** (in a *terminal*)

```sh
cd /Users/yomj/dev/CS348-Project
M=/Users/yomj/dev/mysql-local
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/schema.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/indexes.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/seed.sql
```
`schema.sql` drops the tables and their indexes, so `indexes.sql` must be re-run after it.

## Timing

| § | Section | Time | Running |
|---|---|---|---|
| 1 | Introduction, changes since Stage 2 | 0:25 | 0:25 |
| 2 | SQL injection | 1:05 | 1:30 |
| 3 | Indexes | 1:30 | 3:00 |
| 4 | Transactions and isolation | 1:45 | 4:45 |
| 5 | AI Usage | 0:40 | 5:25 |
| 6 | Close | 0:10 | **5:35** |

## Rubric check

| Rubric item | Weight | Section |
|---|---|---|
| SQL injection protection, with code | 7% | §2 |
| Indexes, the queries/reports each one supports, justification | 6% | §3 |
| Transactions, concurrent access, isolation level choice | 6% | §4 |
| AI Usage (tools, tasks, verification) | 6% | §5 + README |
| Changes since Stage 2 (FAQ 6) | — | §1 |
| GitHub link | required | §6, and submit it |
