-- CS348 Project - Reading Log
-- Stage 3: secondary indexes, and the queries each one exists for.
--
-- Run as root after schema.sql:
--   mysql ... -u root reading_log < db/indexes.sql
--
-- Indexes MySQL already gives us without this file (from schema.sql):
--   Genres.name  UNIQUE            -> genre drop-down   (SELECT ... ORDER BY name)
--   Formats.name UNIQUE            -> format drop-down / check-boxes
--   Books.fk_books_genre  (genre_id)  -> report genre filter, join to Genres
--   Books.fk_books_format (format_id) -> report format filter, join to Formats
--   BookAuthors PRIMARY (book_id, author_id) -> join Books -> BookAuthors
--   BookAuthors.fk_ba_author (author_id)     -> report author filter (EXISTS)
-- InnoDB creates an index for every FOREIGN KEY automatically, which is why
-- those last four exist even though schema.sql never says CREATE INDEX.
--
-- The two below cover the frequent queries that had no index.


-- 1. Books(date_finished)
--    Supports:
--      * Report page (report.py, _ROWS_SQL and _SUMMARY_SQL): the finish-date
--        range filter  WHERE b.date_finished >= :date_from
--                        AND b.date_finished <= :date_to
--        becomes an index range scan instead of reading every book.
--      * Books page and report: ORDER BY b.date_finished DESC.
--    Date is the filter most likely to be used ("what did I read this year?"),
--    and the table only grows as books are logged, so this is the one that
--    matters most as the data gets bigger.
CREATE INDEX idx_books_date_finished ON Books (date_finished);


-- 2. Authors(name, country)
--    Supports:
--      * Author check-boxes on the Books form and the author drop-down on the
--        report (lookups.py, all_authors):
--            SELECT author_id, name, country FROM Authors ORDER BY name
--        This runs on every load of both pages.
--    Before: full table scan + filesort. After: MySQL reads the index in
--    order, so no sort is needed. Including country makes it a *covering*
--    index -- an InnoDB secondary index also stores the primary key
--    (author_id), so every column the query needs is in the index and the
--    table rows are never touched ("Using index" in EXPLAIN).
CREATE INDEX idx_authors_name_country ON Authors (name, country);


-- Deliberately NOT indexed:
--   Books.rating -- only five possible values, so a rating range matches a
--   large share of the table and the optimizer would scan anyway. The index
--   would cost every INSERT/UPDATE something and save nothing.
--   Books.title  -- never filtered or searched on, only displayed.
