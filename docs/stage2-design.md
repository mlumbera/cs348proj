# CS348 Project — Stage 2: Database Design

**Application:** Reading Log — a web app for recording books you have finished and
reporting on your reading.
**Stack:** Python 3.12 + Flask, MySQL 9.4 (InnoDB), accessed with hand-written
parameterized SQL through SQLAlchemy Core. No ORM.

---

## 1. Tables, primary keys, foreign keys

Five tables. DDL is in [`db/schema.sql`](../db/schema.sql); sample data in
[`db/seed.sql`](../db/seed.sql).

### Genres
| Column | Type | Key / constraint |
|---|---|---|
| `genre_id` | INT AUTO_INCREMENT | **PK** |
| `name` | VARCHAR(60) | NOT NULL, UNIQUE |

### Formats
| Column | Type | Key / constraint |
|---|---|---|
| `format_id` | INT AUTO_INCREMENT | **PK** |
| `name` | VARCHAR(30) | NOT NULL, UNIQUE |

Seeded with Hardcover, Paperback, Ebook, Audiobook.

### Authors
| Column | Type | Key / constraint |
|---|---|---|
| `author_id` | INT AUTO_INCREMENT | **PK** |
| `name` | VARCHAR(120) | NOT NULL |
| `country` | VARCHAR(60) | nullable |

### Books
| Column | Type | Key / constraint |
|---|---|---|
| `book_id` | INT AUTO_INCREMENT | **PK** |
| `title` | VARCHAR(200) | NOT NULL |
| `pages` | INT | NOT NULL, `CHECK (pages > 0)` |
| `date_finished` | DATE | NOT NULL |
| `rating` | TINYINT | NOT NULL, `CHECK (rating BETWEEN 1 AND 5)` |
| `genre_id` | INT | NOT NULL, **FK → Genres(genre_id)**, ON DELETE RESTRICT |
| `format_id` | INT | NOT NULL, **FK → Formats(format_id)**, ON DELETE RESTRICT |

One row = one book the user has finished reading.

### BookAuthors
| Column | Type | Key / constraint |
|---|---|---|
| `book_id` | INT | **PK (part 1)**, **FK → Books(book_id)**, ON DELETE CASCADE |
| `author_id` | INT | **PK (part 2)**, **FK → Authors(author_id)**, ON DELETE CASCADE |

Composite primary key `(book_id, author_id)`.

## 2. Why the design looks like this

**Genres and Formats are separate lookup tables rather than text columns on
`Books`.** Two reasons. First, the assignment requires drop-down lists built from
the database (deliverable c) — a table is the natural source for those options.
Second, storing the genre name once instead of repeating it on every book row
avoids the usual update anomaly: renaming "Sci-Fi" to "Science Fiction" is one
UPDATE on one row, and it is impossible to have two spellings of the same genre
in the data.

**`BookAuthors` exists because a book can have several authors and an author
writes several books** — a many-to-many relationship, which a relational database
can only represent with a third table. *Good Omens* in the sample data has two
authors and is the example to show in the demo. The composite primary key
`(book_id, author_id)` is the whole row, and it prevents attaching the same
author to the same book twice.

**Referential actions differ on purpose.** Deleting a book should delete its
authorship rows, because those rows describe that book and are meaningless
without it — hence `ON DELETE CASCADE`. A genre or format that books still
point at must *not* be deletable, because that would leave books without one —
hence `ON DELETE RESTRICT`.

**CHECK constraints on `rating` and `pages`.** The web form validates these too,
but form validation can be bypassed. Putting the rule in the schema means the
database is the last word on what counts as valid data.

## 3. Requirement 1 — insert, update, delete (`/books`)

Code: [`app/books.py`](../app/books.py) (SQL), [`app/app.py`](../app/app.py)
(routes), [`app/templates/books.html`](../app/templates/books.html) (form + table).

| Action | Route | SQL |
|---|---|---|
| List | `GET /books` | `books.list_books()` — `Books` joined to `Genres` and `Formats`, LEFT JOIN through `BookAuthors` to `Authors`, `GROUP_CONCAT` to put all authors in one cell |
| Insert | `POST /books/save` (no `book_id`) | `books.create_book()` — `INSERT INTO Books`, then one `INSERT INTO BookAuthors` per ticked author |
| Edit form | `GET /books/<id>/edit` | `books.get_book()` + `books.get_book_author_ids()` |
| Update | `POST /books/save` (with `book_id`) | `books.update_book()` — `UPDATE Books`, then `DELETE` + re-`INSERT` the `BookAuthors` rows |
| Delete | `POST /books/<id>/delete` | `books.delete_book()` — `DELETE FROM Books`; the `BookAuthors` rows go with it via CASCADE |

**Transaction.** Every save spans two tables, so `create_book` and `update_book`
each run inside `with engine.begin()` — one transaction that either commits
entirely or rolls back entirely. A book is never left with the wrong author list
because the second statement failed. (This is also the transaction example for
Stage 3.)

## 4. Requirement 2 — filter and report (`/report`)

Code: [`app/report.py`](../app/report.py),
[`app/templates/report.html`](../app/templates/report.html).

Six filters, all optional and combinable:

| Filter | Control | SQL fragment |
|---|---|---|
| Finished from / to | two date inputs | `b.date_finished >= :date_from`, `b.date_finished <= :date_to` |
| Rating at least / at most | two selects | `b.rating >= :rating_min`, `b.rating <= :rating_max` |
| Genre | drop-down from `Genres` | `b.genre_id = :genre_id` |
| Author | drop-down from `Authors` | `EXISTS (SELECT 1 FROM BookAuthors ...)` |
| Formats | check-boxes from `Formats` | `b.format_id IN (:format_0, :format_1, ...)` |

`build_filter()` assembles the WHERE clause from whichever filters were filled
in; an empty form yields `1 = 1`, meaning all books. The page then shows the
matching rows plus a summary: **COUNT**, **SUM(pages)**, **AVG(rating)**,
**AVG(pages)**.

Two details worth pointing out in the demo:

- The **author filter uses `EXISTS` rather than a join**. Joining `BookAuthors`
  would produce one row per author, so a two-author book would be counted twice
  and would inflate every total. `EXISTS` asks "does this book have that author?"
  without duplicating the book row.
- The **summary query reads `Books` alone**, with no joins, for the same reason.
  The row-listing query does join (it needs the names), which is why it carries a
  `GROUP BY b.book_id`.

## 5. Deliverable (c) — interface built from the database

All four of these queries are in one file, [`app/lookups.py`](../app/lookups.py):

```sql
SELECT genre_id,  name          FROM Genres  ORDER BY name;   -- genre drop-downs
SELECT format_id, name          FROM Formats ORDER BY name;   -- format drop-down + check-boxes
SELECT author_id, name, country FROM Authors ORDER BY name;   -- author check-boxes + drop-down
```

Nothing in the HTML hard-codes a genre, format, or author — the templates loop
over these result sets to emit the `<option>` and `<input type="checkbox">`
elements. `INSERT INTO Genres (name) VALUES ('Horror')` makes Horror appear in
both drop-downs on the next page load, with no code change. The demo shows this
live.

The one control that is *not* database-driven is the 1–5 rating select. Rating is
not reference data; it is a fixed domain that the `CHECK (rating BETWEEN 1 AND 5)`
constraint defines, so the template renders 1–5 directly. This is a deliberate
choice, not an oversight.

## 6. Demo script (5–15 minutes)

1. **Schema** — open `db/schema.sql`. Walk the five tables, point at the two PKs
   styles (surrogate `AUTO_INCREMENT` vs. the composite key on `BookAuthors`),
   the four FKs, and explain CASCADE vs. RESTRICT (§2).
2. **Requirement 1 — insert.** On `/books`, add a book. Tick **two** authors to
   show the many-to-many write. The new row appears in the table with both names.
3. **Requirement 1 — update.** Edit that book: change the rating and swap the
   authors. Show the row update.
4. **Requirement 1 — code.** Open `app/books.py`. Show `create_book` /
   `update_book` and explain the `with engine.begin()` transaction spanning
   `Books` and `BookAuthors`.
5. **Requirement 2 — report before.** On `/report`, set a date range, a rating
   range, a genre, and tick two formats. Run it. Read out the COUNT / total pages
   / averages.
6. **Change the data.** Back on `/books`, delete one of the books that appeared
   in the report (or change its rating so it falls outside the filter).
7. **Requirement 2 — report after.** Re-run the same report. The row is gone and
   every total has moved. *This before/after is the explicit rubric item.*
8. **Requirement 2 — code.** Open `app/report.py`. Show `build_filter()`
   assembling the WHERE clause, and explain why the author filter uses `EXISTS`
   and why the summary query avoids joins.
9. **Deliverable (c).** Open `app/lookups.py` and the `{% for g in genres %}`
   loops in the templates. Then run
   `INSERT INTO Genres (name) VALUES ('Horror');` in the MySQL client, reload
   `/books`, and show Horror now in the drop-down.
10. **Delete cascade.** Delete the book from step 2 and show in the MySQL client
    that its `BookAuthors` rows went with it.

## 7. Still to do in Stage 3

- **Indexes** — on `Books(date_finished)`, `Books(rating)`, `Books(genre_id)`,
  and `BookAuthors(author_id)`, justified against the report's WHERE clauses and
  the `EXISTS` subquery. To be added with `EXPLAIN` output showing the effect.
- **Transactions and isolation level** — the `engine.begin()` transaction in
  `books.py` is already in place; Stage 3 adds the discussion of MySQL's default
  REPEATABLE READ and whether a different level suits a multi-user version.
- **SQL injection** — bound parameters everywhere (§ below); write up for Stage 3.
- **AI Usage section** — required by the course AI policy.

### On SQL injection (groundwork for Stage 3)

Every query in this project is a fixed SQL string with named placeholders, run
through SQLAlchemy's `text()` with a parameter dictionary. User input is sent to
MySQL separately from the statement, so it can only ever be read as a value,
never as SQL. The variable-length `IN (...)` list in the report is the only place
where SQL text is assembled at runtime, and what is assembled there is the
*parameter names* (`:format_0`, `:format_1`, …) generated from a loop counter —
never the user's values. Routes additionally coerce id and rating filters to
integers and drop anything that is not a number.
