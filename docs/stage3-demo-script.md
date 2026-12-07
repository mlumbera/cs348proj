# Stage 3 Demo — Narration Script

**Target length:** about 8½ minutes (the allowed range is 5–10).
**Format:** screen recording with voice-over.

> Plain text is what you **say**. Blockquotes are what you **do** — don't read those aloud.
> Reword anything so it sounds like you. You need to be able to explain every line.

**Before you hit record:**

> - Start the database: `/Users/yomj/dev/mysql-local/start.sh`
> - Start the app: `cd /Users/yomj/dev/CS348-Project/app && ../venv/bin/python app.py`
> - Three windows, and practise switching between them:
>   1. Browser on `http://127.0.0.1:5000/books`
>   2. Editor with these tabs: `app/db.py`, `app/report.py`, `app/app.py`, `db/indexes.sql`, `app/books.py`, `README.md`
>   3. MySQL shell: `/Users/yomj/dev/mysql-local/bin/mysql --defaults-file=/Users/yomj/dev/mysql-local/my.cnf -u root reading_log`
> - Big editor font; in the MySQL shell, a font big enough that EXPLAIN tables are readable.
> - Run appendix block 1 to check the data is clean (37 books, Norwegian Wood rated 3).

---

## 1 · Introduction and changes since Stage 2 — 45 seconds

> Browser on the Books page.

I'm Michael Lumbera, and this is my Stage 3 demo for CS348: the Reading Log,
a Flask and MySQL app with hand-written parameterized SQL.

I'll cover SQL injection protection, indexes, transactions and isolation
levels, and how I used AI.

Since Stage 2, the schema and pages haven't changed. I added two indexes, set
the isolation level explicitly, moved the report's two queries into one
transaction, and tightened input validation on dates and ids. I'll show each
of those as I go.

---

## 2 · SQL injection — 1 minute 45 seconds

> Editor, `app/books.py`, scroll to `get_book`.

Every query in this app is a fixed SQL string with named placeholders like
`:book_id`. The values go in a separate dictionary. My code never glues user
input into SQL text.

> Editor, `app/db.py`, the docstring at the top.

Those values go to the PyMySQL driver, which escapes each one and inserts it
as a single quoted literal. To be precise about terms, this is parameterized
queries with driver-side escaping, not MySQL server-side `PREPARE`, but the
effect is the same: input is always read as a value, never as SQL.

> Editor, `app/report.py`, `build_filter`.

The report is the only place SQL is built at runtime, because the WHERE clause
depends on which filters are filled in. But every fragment it appends is a
literal written here in the source, and every user value goes into `params`.
For the format check-boxes I generate the placeholder *names* — `format_0`,
`format_1` — from a loop counter. The user controls how many there are, never
what they say.

> MySQL shell — appendix block 2, first query.

Here's what goes wrong without this. If an app glued the title into the query
and someone typed `' OR '1'='1`, the database would receive this — and it
returns every book.

> Run the second query.

What my app actually sends is this: the quotes are escaped, so it looks for a
book literally titled that, and finds nothing.

> Browser, Books page. Add a book: title `'); DROP TABLE Books; --`, 100 pages,
> any date, rating 3, any genre and format. Save.

Let me try it live. The save goes through…

> MySQL shell — appendix block 3.

…and it's just a book title. All five tables are still here.

> Editor, `app/app.py`, `_as_int` and `_as_date`.

Two more layers. The routes convert ids and ratings to integers and dates to
real dates, so the database only receives values of the right type. And the app
logs in as `reading_app`, which can only select, insert, update and delete — it
has no rights to drop or alter tables even if something did get through.

> Browser — delete the `DROP TABLE` book.

---

## 3 · Indexes — 2 minutes 15 seconds

> Editor, `db/indexes.sql`, top comment block.

Some indexes I got from the schema. The UNIQUE names on Genres and Formats
support those two drop-downs. InnoDB also creates an index for every foreign
key, so `Books.genre_id`, `Books.format_id` and `BookAuthors.author_id` are
indexed. Those support the report's genre, format and author filters.

> MySQL shell — appendix block 4.

That's the full list.

> Editor, scroll to index 1.

I added two. The first is on `Books(date_finished)`, for the report's date-range
filter. Date is the main filter, and `Books` is the table that keeps growing.

> MySQL shell — appendix block 5.

For June to August 2025, MySQL does a range scan on the index and looks at 6
rows instead of all 37.

> Run the second query in block 5.

If the range covers every book, the optimizer skips the index and scans the
table, because reading everything in order is cheaper than going through the
index for every row. The index pays off for narrow ranges, which is how the
report is normally used.

> Editor, index 2.

The second is on `Authors(name, country)`. It supports the author check-boxes
on the Books page and the author drop-down on the report, which run on every
page load and sort by name.

> MySQL shell — appendix block 6.

Before this index that was a full scan plus a filesort. Now it says "Using
index": the index already stores name, country, and — because InnoDB secondary
indexes include the primary key — author_id. So it's a covering index. MySQL
reads it in order and never touches the table.

> Editor, bottom of `indexes.sql`.

I deliberately didn't index rating. It only has five values, so a range like
"4 stars and up" matches a big chunk of the table and MySQL would scan anyway.
It would just slow down every insert.

---

## 4 · Transactions and isolation — 2 minutes 30 seconds

> Editor, `app/books.py`, `create_book`.

Saving a book writes two tables — the book, then one BookAuthors row per
author. `engine.begin()` wraps them in one transaction: it commits at the end,
or rolls everything back if any statement fails. So you never get a book
without its authors, or an edit that replaced half the author list.

> Editor, `app/db.py`, the `isolation_level` comment.

I use REPEATABLE READ and set it explicitly here. The main reason is the
report.

> Editor, `app/report.py`, `run_report`.

The report runs two queries: the rows, and the totals. In Stage 2 they ran on
separate connections, so if someone deleted a book between them, the table
and the totals could disagree. Now they're in one transaction. Under REPEATABLE
READ, InnoDB takes a snapshot at the first read, and the second read uses that
same snapshot.

Let me show the snapshot directly.

> MySQL shell — appendix block 7, first two lines.

I've started a transaction and read summer 2025: 6 books, average rating 4.33.

> Browser — edit **Norwegian Wood**, change rating 3 → 5, save.

Another user changes a rating. Notice the save didn't wait: my open
transaction only read, and InnoDB reads don't lock rows.

> MySQL shell — the same SELECT again (block 7, third line).

Inside my transaction it's still 4.33 — same snapshot.

> Block 7, `COMMIT;` and the SELECT once more.

After commit, a new snapshot: 4.67.

> MySQL shell — appendix block 8, first two lines.

Now two writers. I start a transaction and update that book but don't commit.

> Browser — edit **Norwegian Wood**, set rating back to 3, save. The page hangs.

The other user's save is waiting on InnoDB's row lock.

> MySQL shell — `ROLLBACK;`. The browser finishes.

When I roll back, it goes through. So concurrent writes to the same row are
serialized. The limit is that the second save simply overwrites the first —
last write wins. For a personal log that's fine. In a real multi-user version
I'd add a version column and check it in the UPDATE's WHERE clause.

I didn't choose READ COMMITTED because the report's two queries could see
different data. I didn't choose SERIALIZABLE because it makes every SELECT take
locks, so a long report would block people saving books.

---

## 5 · AI Usage — 1 minute

> Editor, `README.md`, scroll to **AI Usage**.

> **Write this part yourself, from your README section.** Cover the four things
> the policy asks for:
> 1. the tool — Claude Code;
> 2. what it helped with — the list in the README;
> 3. how you verified it — your own testing, EXPLAIN, comparing report totals
>    to your own queries, the official docs you checked;
> 4. what you decided or changed yourself.
>
> One concrete example lands better than a list, e.g. the PyMySQL
> "prepared statements" wording that was corrected after checking the driver.

---

## 6 · Close — 15 seconds

> Browser on the Report page.

That's bound parameters for injection, indexes on the date filter and the
author lists, and REPEATABLE READ transactions for the writes and the report.
The code is on GitHub at github.com/mlumbera/cs348proj. Thanks.

---

## Afterwards

> - Appendix block 1: still **37 books**, Norwegian Wood rated **3**?
> - If a rehearsal left the data messy, use block 9.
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

**2 · §2, what string-gluing would do vs. what the app sends**

```sql
SELECT COUNT(*) FROM Books WHERE title = '' OR '1'='1';
SELECT COUNT(*) FROM Books WHERE title = '\' OR \'1\'=\'1';
```
First returns **37**, second **0**.

**3 · §2, after adding the `DROP TABLE` book**

```sql
SELECT book_id, title FROM Books WHERE title LIKE '%DROP TABLE%';
SHOW TABLES;
```

**4 · §3, every index**

```sql
SELECT TABLE_NAME, INDEX_NAME,
       GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS columns
FROM   information_schema.STATISTICS
WHERE  TABLE_SCHEMA = 'reading_log'
GROUP  BY TABLE_NAME, INDEX_NAME;
```

**5 · §3, date range — narrow, then everything**

```sql
EXPLAIN SELECT COUNT(*), SUM(pages) FROM Books b
WHERE b.date_finished >= '2025-06-01' AND b.date_finished <= '2025-08-31';

EXPLAIN SELECT COUNT(*), SUM(pages) FROM Books b
WHERE b.date_finished >= '2025-01-01' AND b.date_finished <= '2026-12-31';
```
First: `type = range`, `key = idx_books_date_finished`, `rows = 6`.
Second: `type = ALL`.

**6 · §3, the author list**

```sql
EXPLAIN SELECT author_id, name, country FROM Authors ORDER BY name;
```
`key = idx_authors_name_country`, `Extra = Using index`.

**7 · §4, snapshot (edit Norwegian Wood in the browser between line 2 and line 3)**

```sql
START TRANSACTION;
SELECT COUNT(*), AVG(rating) FROM Books WHERE date_finished BETWEEN '2025-06-01' AND '2025-08-31';
-- (browser: Norwegian Wood 3 -> 5)
SELECT COUNT(*), AVG(rating) FROM Books WHERE date_finished BETWEEN '2025-06-01' AND '2025-08-31';
COMMIT;
SELECT COUNT(*), AVG(rating) FROM Books WHERE date_finished BETWEEN '2025-06-01' AND '2025-08-31';
```
**6 / 4.3333**, then **4.3333** again, then **4.6667** after COMMIT.

**8 · §4, row lock (save Norwegian Wood in the browser between the two lines)**

```sql
START TRANSACTION;
UPDATE Books SET rating = 1 WHERE title = 'Norwegian Wood';
-- (browser: Norwegian Wood -> 3, save; it hangs)
ROLLBACK;
```
Roll back within ~45 seconds. MySQL gives up waiting for a lock after 50
seconds (`innodb_lock_wait_timeout`), and the browser would show an error. After the rollback
the browser's save completes and the rating is back to **3**.

**9 · Afterwards — full reset, if needed** (in a *terminal*, not the shell)

```sh
cd /Users/yomj/dev/CS348-Project
M=/Users/yomj/dev/mysql-local
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/schema.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/indexes.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/seed.sql
```
`schema.sql` drops the tables, which drops their indexes too, so `indexes.sql`
must be re-run after it.

## Timing

| § | Section | Time | Running |
|---|---|---|---|
| 1 | Introduction, changes since Stage 2 | 0:45 | 0:45 |
| 2 | SQL injection | 1:45 | 2:30 |
| 3 | Indexes | 2:15 | 4:45 |
| 4 | Transactions and isolation | 2:30 | 7:15 |
| 5 | AI Usage | 1:00 | 8:15 |
| 6 | Close | 0:15 | **8:30** |

## Rubric check

| Rubric item | Weight | Section |
|---|---|---|
| SQL injection protection, with code | 7% | §2 |
| Indexes, the queries/reports each one supports, justification | 6% | §3 |
| Transactions, concurrent access, isolation level choice | 6% | §4 |
| AI Usage (tools, tasks, verification) | 6% | §5 + README |
| Changes since Stage 2 (FAQ 6) | — | §1 |
| GitHub link | required | §6, and submit it |
