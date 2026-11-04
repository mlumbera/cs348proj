# Stage 2 Demo — Narration Script

**Target length:** 10–12 minutes (the limit is 5–15).
**Format:** screen recording with voice-over.

> Lines in plain text are what you **say**.
> Lines in blockquotes are what you **do** — don't read these aloud.

**Before you hit record:**

> - Start the database: `/Users/yomj/dev/mysql-local/start.sh`
> - Start the app: `cd /Users/yomj/dev/CS348-Project/app && ../venv/bin/python app.py`
> - Open three windows and practise switching between them:
>   1. Browser on `http://127.0.0.1:5000/books`
>   2. Your editor with `db/schema.sql`, `app/books.py`, `app/report.py`, `app/lookups.py` open as tabs
>   3. A MySQL shell: `/Users/yomj/dev/mysql-local/bin/mysql --defaults-file=/Users/yomj/dev/mysql-local/my.cnf -u root reading_log`
> - Make the editor font big enough to read in the recording.
> - Check the Books page says **37 books read**. If it doesn't, reload the seed data so the
>   numbers below match: `mysql ... reading_log < db/schema.sql` then `< db/seed.sql`.

---

## 1 · Introduction — 30 seconds

> Browser on the Books page.

Hi, I'm Michael Lumbera, and this is my Stage 2 demo for CS348.

My project is a reading log — a web app for recording books I've finished and
running reports on them. It's a Flask application in Python, and the database is
MySQL. All the SQL is written by hand with parameterized queries; I'm not using
an ORM, because I wanted the queries to be explicit.

I'll cover the database design first, then Requirement 1, then Requirement 2.

---

## 2 · Database design — 2 minutes

> Switch to the editor, open `db/schema.sql`. Scroll slowly as you talk.

There are five tables.

> Point at `Genres` and `Formats`.

`Genres` and `Formats` are small lookup tables. Each has an auto-increment
integer primary key and a name with a UNIQUE constraint on it. Formats are
hardcover, paperback, ebook and audiobook.

I made these separate tables for two reasons. One, the assignment asks for
drop-down lists built from the database, and a table is the natural place to read
those options from. Two, the genre name gets stored once instead of being
repeated on every book row — so if I want to rename a genre, that's one UPDATE on
one row, and it's impossible to end up with two different spellings of the same
genre in my data.

> Point at `Authors`.

`Authors` has an id, a name and a country.

> Point at `Books`.

`Books` is the main table — one row is one book I've finished. It has the title,
page count, the date I finished it, a rating, and two foreign keys: `genre_id`
pointing at `Genres`, and `format_id` pointing at `Formats`.

> Point at the two CHECK constraints.

I put CHECK constraints on rating and pages — rating has to be between 1 and 5,
and pages has to be greater than zero. The web form checks these too, but form
validation can be bypassed, so I wanted the database to have the final say on
what counts as valid data.

> Point at `BookAuthors`.

The last table is `BookAuthors`. A book can have more than one author, and an
author writes more than one book — that's a many-to-many relationship, and in a
relational database you can only represent that with a third table. Its primary
key is the pair `(book_id, author_id)` together, which also means the same author
can't be attached to the same book twice.

> Point at the ON DELETE clauses.

The foreign keys behave differently on purpose. Deleting a book cascades to
`BookAuthors`, because those rows describe that book and mean nothing without it.
But the genre and format foreign keys are RESTRICT — you can't delete a genre
while books still point at it, because that would leave those books without one.

I'll show the cascade actually happening at the end.

---

## 3 · Requirement 1: inserting a book — 1 minute 30 seconds

> Switch to the browser, Books page. Scroll so the form and the table are both visible.

This is the Books page. The form at the top adds a book, and the table below
lists everything in the database — right now, 37 books.

> Fill in the form as you narrate:
> - **Title:** `The Word for World Is Forest`
> - **Pages:** `189`
> - **Date finished:** today's date
> - **Rating:** `5`
> - **Genre:** `Science Fiction`
> - **Format:** `Paperback`
> - **Authors:** tick `Ursula K. Le Guin`

I'll add a book I just finished. Title, page count, the date, a rating of 5,
genre is science fiction, format paperback, and I tick the author.

> Click **Add book**.

> Point at the green confirmation, then at the new top row of the table.

That's one INSERT into `Books` and one INSERT into `BookAuthors`, and the new row
shows up in the table with the author's name resolved.

---

## 4 · Requirement 1: updating and the many-to-many — 1 minute

> Click **Edit** on the row you just added.

The edit link loads the same form, pre-filled. Notice the author checkbox is
already ticked — that's read back out of `BookAuthors`.

> Change **Format** to `Ebook`. Click **Save changes**. Point at the updated row.

I'll switch the format to ebook and save. That's an UPDATE.

> Scroll down the table to find **Good Omens**.

Here's why the `BookAuthors` table exists — *Good Omens* has two authors, Neil
Gaiman and Terry Pratchett, and they both show up in one row. That's the
many-to-many join working.

---

## 5 · Requirement 1: the code — 1 minute 30 seconds

> Switch to the editor, open `app/books.py`. Scroll to `create_book`.

Here's the code behind that. This is `create_book`.

> Point at the `with engine.begin()` line.

The important line is this one — `with engine.begin()`. That opens a
transaction. Saving a book touches two tables, `Books` and then `BookAuthors`,
and I don't want a book to end up in the database with the wrong author list
because the second statement failed. Inside this block, either both writes commit
or neither does.

> Point at the `text(...)` call and the parameter dictionary.

And this is how every query in the project is written — the SQL is a fixed string
with named placeholders like `:title`, and the values go in separately as a
dictionary. The user's input never gets concatenated into the SQL text. That's
my SQL injection protection, which I'll go into properly in Stage 3.

> Scroll to `update_book`.

`update_book` is the same shape — it updates the `Books` row, then deletes the
old `BookAuthors` rows and re-inserts the ticked ones. I chose to clear and
rewrite rather than work out which authors changed, because it's simpler and
it's safe inside the transaction.

> Scroll to `LIST_BOOKS_SQL` at the top.

And this is the query that fills the table. It joins `Books` to `Genres` and
`Formats` to turn the foreign keys into readable names, then left-joins through
`BookAuthors` to `Authors` and uses `GROUP_CONCAT` to collapse all the authors
into a single cell — that's how *Good Omens* showed two names on one row.

---

## 6 · Requirement 2: the report, before — 1 minute 30 seconds

> Switch to the browser, click **Report**.

This is the report page. There are six filters: a date range for when I finished
the book, a rating range, a genre, an author, and format checkboxes. They all
combine, and any of them can be left blank.

> Set **Genre** to `Science Fiction` and **Rating at least** to `4`.
> Click **Run report**.

I'll ask for science fiction rated 4 or better.

> Point at the summary row. Expected: **9 books · 3,084 total pages · 4.67 avg rating · 343 avg pages**

Nine books, just over three thousand pages, average rating 4.67. The book I added
a minute ago is in there.

> Point it out in the results table.

---

## 7 · Requirement 2: change the data, run it again — 1 minute

> Before deleting, switch to the MySQL shell and run:
> ```sql
> SELECT book_id FROM Books WHERE title = 'The Word for World Is Forest';
> ```
> Note the id — it'll be 38 or higher, since auto-increment keeps climbing each
> time you rehearse. Read out whatever you actually get, and use it in the query below.
> ```sql
> SELECT * FROM BookAuthors WHERE book_id = 38;   -- use your actual id
> ```

Before I change anything — that book has one row in
`BookAuthors`.

> Switch to the browser, Books page, find the row, click **Delete**.

Now I'll delete it.

> Click **Report** and re-run the same filters (Science Fiction, rating at least 4).

And running exactly the same report again —

> Point at the summary. Expected: **8 books · 2,895 total pages · 4.62 avg rating · 362 avg pages**

— eight books now instead of nine, the page total has dropped, and both averages
have moved. That's the report reflecting the change.

> Switch to the MySQL shell:
> ```sql
> SELECT * FROM BookAuthors WHERE book_id = 38;   -- use your actual id
> ```

And the authorship row is gone too — I never deleted that myself, the ON DELETE
CASCADE on the foreign key did it.

---

## 8 · Requirement 2: the code — 2 minutes

> Switch to the editor, open `app/report.py`. Scroll to `build_filter`.

Here's how the filtering works. Rather than writing a separate query for every
combination of filters, `build_filter` assembles the WHERE clause from whichever
filters the user actually filled in.

> Point at the `if date_from:` block.

Each filter that's present appends one condition and binds one parameter. If
nothing is filled in at all, the clause comes out as `1 = 1`, which just means
every book.

> Point at the `author_id` block and the EXISTS subquery.

This one is worth explaining. The author filter uses an EXISTS subquery instead
of joining `BookAuthors`. If I joined, a book with two authors would come back as
two rows, so *Good Omens* would get counted twice and it would inflate every
total in the summary. EXISTS just asks "does this book have that author?" and
doesn't duplicate the row.

> Point at the `format_ids` loop.

The format checkboxes are the one place where the SQL text varies at runtime,
because the user can tick any number of them. What I generate here is the
*parameter names* — `:format_0`, `:format_1`, and so on — from a loop counter.
The user's actual values still go in as bound parameters. So even here, nothing
the user types becomes SQL.

> Scroll up to `_SUMMARY_SQL`.

And the summary query — COUNT, SUM of pages, and the two averages — reads the
`Books` table on its own with no joins at all, for the same reason: joining would
double-count co-authored books.

---

## 9 · Building the interface from the database — 1 minute 30 seconds

> Open `app/lookups.py`.

The assignment asks for the drop-downs and checkbox lists to be built from the
database rather than hard-coded, so I kept all of those queries in one file.

> Point at each of the three functions.

Three queries: all the genres, all the formats, all the authors. The templates
loop over these results to generate the `<option>` and checkbox elements.

> Open `app/templates/report.html`, scroll to the genre `<select>`.

You can see it here — there's no list of genres written into the HTML, just a
loop over whatever the query returned.

> Switch to the MySQL shell:
> ```sql
> INSERT INTO Genres (name) VALUES ('Horror');
> ```

So if I add a new genre directly in the database —

> Switch to the browser, reload the Report page, open the genre drop-down.

— and reload the page, Horror is in the drop-down. I didn't change any code.

> Switch back to the MySQL shell and clean up:
> ```sql
> DELETE FROM Genres WHERE name = 'Horror';
> ```

One thing I'll point out: the rating selector is 1 to 5 written directly in the
template, and that's deliberate. Rating isn't reference data — it's a fixed range
that the CHECK constraint on the table defines. Genres, formats and authors are
the lists that can actually grow, and those all come from the database.

---

## 10 · Close — 20 seconds

So that's the five-table design, inserting, updating and deleting books,
filtering into a report that reflects the changes, and the interface being built
from the database.

For Stage 3 I'll be adding indexes to support the report queries, and going into
the SQL injection protection and the transaction isolation levels in more detail.

Thanks for watching.

---

## Afterwards

> - Re-run the report once to confirm you're back to **37 books** on the Books page.
> - If you deleted anything else by accident, reload the seed:
>   `mysql ... reading_log < db/schema.sql` then `< db/seed.sql`
> - Check the recording actually captured the audio before you submit.

## Rubric check

| Rubric item | Weight | Covered in |
|---|---|---|
| Database design | 10% | §2 |
| Req 1 demo complete (insert, update, delete) | 25% | §3, §4, §7 |
| Req 1 source code discussed | (same) | §5 |
| Req 2 demo complete (filter, report before/after) | 25% | §6, §7 |
| Req 2 source code discussed | (same) | §8 |
| Interface built with data from the DB | 5% | §9 |
