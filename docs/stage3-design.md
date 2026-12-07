# CS348 Project — Stage 3: SQL Injection, Indexes, Transactions

**Application:** Reading Log — Flask + MySQL 9.4 (InnoDB), hand-written
parameterized SQL through SQLAlchemy Core, no ORM.
**Code:** https://github.com/mlumbera/cs348proj
**Demo script:** [`stage3-demo-script.md`](stage3-demo-script.md)
**AI Usage:** [README → AI Usage](../README.md#ai-usage)

---

## 1. Changes since Stage 2

| Change | Where | Why |
|---|---|---|
| Two new indexes: `Books(date_finished)`, `Authors(name, country)` | `db/indexes.sql` | Support the report's date filter and the author lists (§3) |
| Isolation level set explicitly to REPEATABLE READ | `app/db.py`, `create_engine(...)` | The choice is written in our code, not inherited from server config (§4) |
| The report's two queries now share one transaction | `app/report.py`, `run_report` | Rows and totals always describe the same snapshot (§4) |
| Dates and ids from forms are converted to Python types before use | `app/app.py`, `_as_date`, `_read_book_form` | Bad input gets a clear message instead of a MySQL error or a silently truncated date (§2) |

The schema, the five tables and both pages are unchanged.

---

## 2. SQL injection protection

### Primary defence: bound parameters everywhere

Every statement is a fixed SQL string containing named placeholders, run with
SQLAlchemy's `text()` and a separate dictionary of values:

```python
# app/books.py — get_book
query_one("""
    SELECT book_id, title, pages, date_finished, rating, genre_id, format_id
    FROM   Books
    WHERE  book_id = :book_id
""", book_id=book_id)
```

Our code never puts a user value into the SQL string; it hands the statement
and the values to the driver separately. The PyMySQL driver then escapes each
value and substitutes it as a quoted literal: quotes and backslashes in the
input are escaped, numbers stay numbers. So whatever the user typed arrives at
the server as *one value* where `:book_id` is. It cannot end a string, add an
`OR`, or start a second statement. This holds for every INSERT, UPDATE, DELETE
and SELECT in `books.py`, `report.py` and `lookups.py`. There is no `+` or
f-string building SQL out of user values anywhere in the project.

**Precise terminology:** these are *parameterized queries with driver-side
escaping*, not server-side prepared statements (`PREPARE`/`EXECUTE`). PyMySQL
does not use MySQL's binary prepared-statement protocol. The protection is
the same in practice, because the escaping is done by the driver, written
against MySQL's quoting rules, and is never skipped. Switching to server-side
prepared statements would mean changing the driver (e.g. `mysql-connector`
with `prepared=True`); the application SQL would not change.

### The one dynamic query: the report filter

The report's `WHERE` clause depends on which filters are filled in, so it is
built at runtime (`app/report.py`, `build_filter`). It stays safe because:

1. **Every SQL fragment it appends is a literal in the source code**, for
   example `"b.date_finished >= :date_from"`. The fragments are chosen by which
   filters are present; they are never copied from the request.
2. **Every user value goes into `params`**, never into the SQL text.
3. **Format check-boxes** produce a variable-length `IN (...)`. The code
   generates the *placeholder names* `:format_0, :format_1, …` from a loop
   counter, and binds each ticked value to one of them. The request decides
   how many placeholders there are, but never what they say.

### Second layer: type conversion in the routes

`app/app.py` converts input before it reaches the SQL layer:
- `_as_int` for ids, ratings and pages. `"1 OR 1=1"` is not an int, so it is
  dropped.
- `_as_date` for dates. Only `YYYY-MM-DD` parses; anything else is dropped
  (report) or rejected with a message (book form).

This is not what stops injection — bound parameters do that — but it means
the database is only ever handed values of the right type.

### Third layer: least privilege

The app connects as `reading_app`, which has only
`SELECT, INSERT, UPDATE, DELETE ON reading_log.*`. It has no `DROP`,
`ALTER` or `CREATE` rights. Even if an injection were possible, it could not
drop or alter a table.

### What an attack does (tested)

| Input | Result |
|---|---|
| Book title `'); DROP TABLE Books; --` | Saved as an ordinary title. All five tables still exist. |
| `/report?genre_id=1 OR 1=1` | Not an integer, so the genre filter is ignored. All books are shown, the same as having no genre filter. |
| `/report?date_from=2025-01-01' OR '1'='1` | Not a date, so the date filter is ignored. |

---

## 3. Indexes

DDL and comments: [`db/indexes.sql`](../db/indexes.sql). Indexes MySQL creates
automatically are listed too, because they serve the same queries.

### Indexes added in Stage 3

| Index | Query it supports | Used by |
|---|---|---|
| `idx_books_date_finished` on `Books(date_finished)` | `WHERE b.date_finished >= :date_from AND b.date_finished <= :date_to` | **Report page** — date-range filter, in both the rows query and the totals query (`report.py`, `_ROWS_SQL` / `_SUMMARY_SQL`) |
| `idx_authors_name_country` on `Authors(name, country)` | `SELECT author_id, name, country FROM Authors ORDER BY name` | **Books page** author check-boxes and **Report page** author drop-down (`lookups.py`, `all_authors`). Runs on every load of both pages. |

**Why `date_finished`:** it is the report's main filter ("what did I read
this summer?"), and `Books` is the table that keeps growing. Without the
index every report with a date range reads every book.

**Why `(name, country)` rather than `(name)`:** InnoDB secondary indexes also
store the primary key, so this index holds `name, country, author_id` —
every column the query needs. MySQL reads the index in order and never touches
the table rows (a *covering index*), and the `ORDER BY` needs no sort.

### EXPLAIN, before and after

Author list — `SELECT author_id, name, country FROM Authors ORDER BY name`:

| | type | key | Extra |
|---|---|---|---|
| Before | `ALL` | — | `Using filesort` |
| After | `index` | `idx_authors_name_country` | `Using index` |

Date range, June–August 2025 (6 of 37 books):

| | type | key | rows examined |
|---|---|---|---|
| Before | `ALL` | — | 37 |
| After | `range` | `idx_books_date_finished` | 6 |

The optimizer decides per query. For a range that covers every book
(2025-01-01 to 2026-12-31), EXPLAIN shows `ALL` even with the index, because
reading the table straight through is cheaper than looking up every row
through the index. The index helps the *selective* date ranges, which are the
common case.

### Indexes that already existed (from `schema.sql`)

| Index | Created by | Query it supports |
|---|---|---|
| `Genres.name` UNIQUE | `UNIQUE` constraint | Genre drop-down, `ORDER BY name` (covering: `Using index`) |
| `Formats.name` UNIQUE | `UNIQUE` constraint | Format drop-down and check-boxes, `ORDER BY name` |
| `Books(genre_id)` | FK `fk_books_genre` | Report genre filter; join `Books → Genres` |
| `Books(format_id)` | FK `fk_books_format` | Report format check-boxes (`IN (...)`); join `Books → Formats` |
| `BookAuthors` PK `(book_id, author_id)` | Primary key | Join `Books → BookAuthors` on both pages; loading a book's authors for the edit form |
| `BookAuthors(author_id)` | FK `fk_ba_author` | Report author filter. EXPLAIN shows MySQL starting from this index (`ref`, 2 rows) and then fetching each book by primary key (`eq_ref`). |

InnoDB requires an index on every foreign key column, so it creates one when
the FK is declared.

### Deliberately not indexed

- **`Books.rating`** — only 5 possible values. A rating range like "4 or
  more" matches a large share of the table, so the optimizer would scan
  anyway. The index would add a cost to every insert and update and give
  nothing back.
- **`Books.title`** — displayed, never filtered on.

---

## 4. Transactions and isolation level

### Where the transactions are

| Operation | Code | What is inside the transaction |
|---|---|---|
| Add a book | `books.py`, `create_book` | `INSERT INTO Books`, then one `INSERT INTO BookAuthors` per ticked author |
| Edit a book | `books.py`, `update_book` | `UPDATE Books`, `DELETE FROM BookAuthors WHERE book_id = …`, re-insert the ticked authors |
| Delete a book | `books.py`, `delete_book` | `DELETE FROM Books` (BookAuthors rows go by `ON DELETE CASCADE` in the same statement) |
| Run the report | `report.py`, `run_report` | The rows `SELECT` and the totals `SELECT` |

`with engine.begin() as conn:` issues `BEGIN`, commits when the block ends
normally, and rolls back if any statement raises. Saving a book touches two
tables, so this guarantees atomicity: a book is never left without the
authors that were ticked, and an edit never half-replaces an author list.

### Isolation level: REPEATABLE READ (set in `app/db.py`)

It is InnoDB's default, but it is set explicitly on the engine so the choice
lives in our code.

**Why it fits this app:**

- **The report needs a consistent snapshot.** The report is two queries.
  Under REPEATABLE READ, InnoDB takes a snapshot at the first `SELECT` of the
  transaction, and the second `SELECT` reads the same snapshot. If another user
  deletes a book between the two, the table and the totals still agree.
  In Stage 2 the two queries ran on separate connections, so this could go
  wrong (e.g. 12 rows listed, "11 books" in the totals); Stage 3 fixes it.
- **No dirty reads.** A report never shows a book whose save is still in
  progress and might roll back.
- **Plain reads do not block writes.** InnoDB serves `SELECT` from the
  snapshot (MVCC) without taking locks, so someone running a big report does
  not stop someone else from saving a book.

**Why not the others:**

| Level | Verdict |
|---|---|
| READ UNCOMMITTED | Dirty reads — a report could count a book that is then rolled back. No. |
| READ COMMITTED | Each `SELECT` sees the latest committed data, so the report's two queries could disagree. It would be acceptable for the single-statement writes, but there is no gain over REPEATABLE READ here. |
| SERIALIZABLE | InnoDB turns every plain `SELECT` into a locking read. A long report would then block anyone trying to save a book, and vice versa, with no anomaly in this app that would justify it. |

### Concurrent access: what happens with several users

- **Two users edit the same book at once.** InnoDB takes a row lock on the
  `UPDATE`. The second user's save waits until the first commits, then runs.
  Saves never interleave, but the second save **overwrites** the first. This is
  "last write wins", a lost update. For a personal reading log that is
  acceptable. A fix for a real multi-user version would be optimistic
  concurrency: add a `version` column, put `WHERE book_id = :id AND version =
  :version` in the UPDATE, and tell the user if 0 rows were updated.
- **User A reports while user B edits.** No blocking in either direction (MVCC).
  A sees the data as of the start of the report; B's change shows up on A's
  next report.
- **A book is deleted while someone else has its edit form open.** On save,
  the `UPDATE` matches 0 rows. If any authors are ticked, the `BookAuthors`
  insert then fails its foreign key, and the whole transaction rolls back, so
  no orphan rows are created. *Known limitation:* the user sees an error page
  rather than a friendly "this book was deleted" message.
- **An author is deleted while a book form has them ticked.** Same pattern:
  the FK rejects the `BookAuthors` insert, and the transaction rolls back the
  book insert too.

---

## 5. AI Usage

See [README → AI Usage](../README.md#ai-usage).
