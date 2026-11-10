# Stage 2 Demo — Narration Script

**Target length:** 7 minutes (the allowed range is 5–15).
**Format:** screen recording with voice-over.

> Plain text is what you **say**. Blockquotes are what you **do** — don't read those aloud.

**Before you hit record:**

> - Start the database: `/Users/yomj/dev/mysql-local/start.sh`
> - Start the app: `cd /Users/yomj/dev/CS348-Project/app && ../venv/bin/python app.py`
> - Three windows, and practise switching between them:
>   1. Browser on `http://127.0.0.1:5000/books`
>   2. Editor with `db/schema.sql`, `app/books.py`, `app/report.py`, `app/lookups.py` open as tabs
>   3. MySQL shell: `/Users/yomj/dev/mysql-local/bin/mysql --defaults-file=/Users/yomj/dev/mysql-local/my.cnf -u root reading_log`
> - Big editor font.
> - Books page should say **37 books read**. If not, reload the seed so the numbers below match.

---

## 1 · Introduction — 20 seconds

> Browser on the Books page.

I'm Michael Lumbera, and this is my Stage 2 demo for CS348.

My project is a reading log — a web app for recording books I've finished and
running reports on them. It's Flask and Python on top of MySQL, and all the SQL
is hand-written with parameterized queries rather than an ORM.

---

## 2 · Database design — 1 minute 10 seconds

> Editor, `db/schema.sql`. Scroll steadily.

Five tables.

> Point at `Genres` and `Formats`.

`Genres` and `Formats` are lookup tables — an auto-increment primary key and a
UNIQUE name. They're separate tables so the drop-downs can be built from the
database, and so a genre name is stored once instead of being repeated on every
book row.

> Point at `Authors`, then `Books`.

`Authors` is id, name, country. `Books` is the main table — one row per book I've
finished, with title, pages, the date, a rating, and two foreign keys to
`Genres` and `Formats`.

> Point at the CHECK constraints.

Rating is constrained to 1 through 5 and pages has to be positive. The form
checks that too, but form validation can be bypassed, so the database has the
final say.

> Point at `BookAuthors`.

`BookAuthors` handles the many-to-many — a book can have several authors and an
author writes several books, which needs a third table. Its primary key is the
pair of columns together, so the same author can't be attached twice.

> Point at the ON DELETE clauses.

Deleting a book cascades to `BookAuthors`, because those rows mean nothing
without the book. The genre and format keys are RESTRICT instead — you can't
delete a genre while books still point at it. I'll show the cascade later.

---

## 3 · Requirement 1: insert and update — 1 minute 15 seconds

> Browser, Books page, form and table both visible.

This is the Books page — the form adds a book, the table below shows all 37.

> Fill in: **Title** `The Word for World Is Forest` · **Pages** `189` ·
> **Date** today · **Rating** `5` · **Genre** `Science Fiction` ·
> **Format** `Paperback` · tick **Ursula K. Le Guin**. Click **Add book**.

I'll add a book — title, pages, date, rating, genre, format, and tick the
author.

> Point at the new top row.

That's one INSERT into `Books` and one into `BookAuthors`.

> Click **Edit** on that row.

Edit loads the same form pre-filled — the author checkbox is already ticked,
read back out of `BookAuthors`.

> Change **Format** to `Ebook`, click **Save changes**, point at the updated row.

Switching the format to ebook — that's the UPDATE.

> Scroll to **Good Omens** in the table.

And here's the many-to-many in practice: *Good Omens* has two authors and both
appear on one row.

---

## 4 · Requirement 1: the code — 55 seconds

> Editor, `app/books.py`, scroll to `create_book`.

This is `create_book`.

> Point at `with engine.begin()`.

This line opens a transaction. The save writes to two tables, and I don't want a
book left with the wrong author list because the second write failed — so either
both commit or neither does.

> Point at the `text(...)` call and the parameter dictionary.

And this is every query in the project: fixed SQL with named placeholders, values
passed separately as a dictionary. User input is never concatenated into the SQL.
That's my injection protection — more on that in Stage 3.

> Scroll to `LIST_BOOKS_SQL`.

The table itself comes from this query — joins to turn the foreign keys into
names, and `GROUP_CONCAT` to put all of a book's authors in one cell.

---

## 5 · Requirement 2: the report, before and after — 1 minute 25 seconds

> Browser, click **Report**.

Six filters: finish-date range, rating range, genre, author, and format
checkboxes. They all combine and any can be left blank.

> Set **Genre** `Science Fiction`, **Rating at least** `4`. Click **Run report**.

Science fiction, rated 4 or better.

> Point at the summary. Expected: **9 books · 3,084 pages · 4.67 avg rating · 343 avg pages**

Nine books, three thousand pages, average rating 4.67 — including the one I just
added.

> MySQL shell — paste both lines. **Keep this window open for the rest of the demo**;
> `@bid` is remembered only for as long as this session stays connected.
> ```sql
> SELECT @bid := book_id AS book_id FROM Books WHERE title = 'The Word for World Is Forest';
> SELECT COUNT(*) AS authorship_rows FROM BookAuthors WHERE book_id = @bid;
> ```
> Second query shows **1**.

That book has one row in `BookAuthors`.

> Browser, Books page, **Delete** that row. Then **Report**, same filters, **Run report**.

Now I delete it and run the identical report again.

> Point at the summary. Expected: **8 books · 2,895 pages · 4.62 avg rating · 362 avg pages**

Eight books, the page total is down, both averages moved.

> Same MySQL window, paste again — identical query, no editing:
> ```sql
> SELECT COUNT(*) AS authorship_rows FROM BookAuthors WHERE book_id = @bid;
> ```
> Now shows **0**. The book row is gone but `@bid` still holds its id, which is
> what makes this a real proof rather than a query that returns nothing anyway.

And the authorship row is gone — I didn't delete it, the cascade did.

---

## 6 · Requirement 2: the code — 1 minute 5 seconds

> Editor, `app/report.py`, `build_filter`.

Instead of a query per filter combination, `build_filter` assembles the WHERE
clause from whichever filters were filled in. Each one appends a condition and
binds a parameter; if none are set it comes out as `1 = 1`, meaning every book.

> Point at the EXISTS subquery.

The author filter uses EXISTS rather than a join. A join would return a
two-author book twice, so *Good Omens* would be counted twice and every total in
the summary would be inflated. EXISTS just asks whether the book has that author.
The summary query avoids joins for the same reason.

> Point at the `format_ids` loop.

The format checkboxes are the only place the SQL text varies at runtime, since
any number can be ticked. What varies is the parameter *names* — `:format_0`,
`:format_1` — generated from a loop counter. The values are still bound.

---

## 7 · Building the interface from the database — 45 seconds

> Editor, `app/lookups.py`.

The drop-downs and checkboxes have to come from the database, so I kept those
queries in one file — genres, formats, authors.

> Open `app/templates/report.html`, the genre `<select>`.

No genres written into the HTML, just a loop over the query result.

> MySQL shell:
> ```sql
> INSERT INTO Genres (name) VALUES ('Horror');
> ```
> Then reload the Report page and open the genre drop-down. Horror is in it.
> (It appears on the Books page form too, if you want to show both.)

Adding a genre straight to the database — and after a reload it's in the
drop-down, with no code change.

> MySQL shell, to put the data back:
> ```sql
> DELETE FROM Genres WHERE name = 'Horror';
> ```

The one hard-coded list is the 1-to-5 rating, and that's deliberate — it's a
fixed range the CHECK constraint defines, not reference data.

---

## 8 · Close — 15 seconds

So: the five-table design, inserting, updating and deleting books, a report that
reflects those changes, and the interface built from the database. Stage 3 will
cover indexes, injection protection and isolation levels in more depth.

Thanks for watching.

---

## Afterwards

> - Books page back to **37 books**?
> - If a rehearsal left the data messy, reload: `mysql ... reading_log < db/schema.sql`, then `< db/seed.sql`
> - Confirm the recording captured audio before submitting.

---

## Appendix — every MySQL command, in order

Open the shell once, before recording, and leave it open the whole time:

```sh
/Users/yomj/dev/mysql-local/bin/mysql --defaults-file=/Users/yomj/dev/mysql-local/my.cnf -u root reading_log
```

**1 · Before recording — confirm the data is clean**

```sql
SELECT COUNT(*) AS books FROM Books;
```
Expect **37**. If it isn't, reset with the commands in block 5.

**2 · §5, before deleting the book**

```sql
SELECT @bid := book_id AS book_id FROM Books WHERE title = 'The Word for World Is Forest';
SELECT COUNT(*) AS authorship_rows FROM BookAuthors WHERE book_id = @bid;
```
Shows the id, then **1**.

**3 · §5, after deleting it in the browser** — same window, same query

```sql
SELECT COUNT(*) AS authorship_rows FROM BookAuthors WHERE book_id = @bid;
```
Shows **0**. Don't close or reopen the shell between blocks 2 and 3 — `@bid`
lives in the session, and reconnecting loses it.

**4 · §7, the dynamic drop-down**

```sql
INSERT INTO Genres (name) VALUES ('Horror');
```
Reload the Report page, open the genre drop-down, then put it back:
```sql
DELETE FROM Genres WHERE name = 'Horror';
```

**5 · Afterwards — reset the data if a rehearsal left it messy**

Run these in a *terminal*, not the MySQL shell:

```sh
cd /Users/yomj/dev/CS348-Project
M=/Users/yomj/dev/mysql-local
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/schema.sql
$M/bin/mysql --defaults-file=$M/my.cnf -u root reading_log < db/seed.sql
```

This drops and rebuilds every table, so it always returns you to exactly 37
books. Book ids restart from 1, so the id you see in block 2 will differ between
rehearsals — nothing in the demo depends on its value.

## Timing

| § | Section | Time | Running |
|---|---|---|---|
| 1 | Introduction | 0:20 | 0:20 |
| 2 | Database design | 1:10 | 1:30 |
| 3 | Req 1 — insert and update | 1:15 | 2:45 |
| 4 | Req 1 — code | 0:55 | 3:40 |
| 5 | Req 2 — report before/after | 1:25 | 5:05 |
| 6 | Req 2 — code | 1:05 | 6:10 |
| 7 | Interface from the DB | 0:45 | 6:55 |
| 8 | Close | 0:15 | **7:10** |

## Rubric check

| Rubric item | Weight | Section |
|---|---|---|
| Database design | 10% | §2 |
| Req 1 demo complete (insert, update, delete) | 25% | §3, §5 |
| Req 1 source code discussed | (same) | §4 |
| Req 2 demo complete (filter, report before/after) | 25% | §5 |
| Req 2 source code discussed | (same) | §6 |
| Interface built with data from the DB | 5% | §7 |
