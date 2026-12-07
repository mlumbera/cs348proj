"""Requirement 2: filter the books and display a report.

The user can combine six filters: a finish-date range, a rating range, a genre,
an author, and any subset of formats. Rather than writing one query per
combination, the WHERE clause is assembled from whichever filters were actually
filled in.

How this stays safe from SQL injection: the strings appended to the WHERE
clause are fixed fragments written here in the source, and every user value
goes in as a bound parameter (:date_from, :rating_min, ...). No user input is
ever concatenated into the SQL text. The list of ticked format check-boxes is
variable-length, so we generate the *parameter names* (:format_0, :format_1,
...) and bind each ticked value to one of them -- the names come from a
counter, not from the request.
"""

from sqlalchemy import text

from db import engine

# The report's filtered rows, with the foreign keys resolved to names. The
# author column is built with GROUP_CONCAT over a LEFT JOIN so a book appears
# once no matter how many authors it has.
_ROWS_SQL = """
    SELECT  b.book_id,
            b.title,
            b.pages,
            b.date_finished,
            b.rating,
            g.name AS genre,
            f.name AS format,
            COALESCE(GROUP_CONCAT(a.name ORDER BY a.name SEPARATOR ', '), '') AS authors
    FROM        Books       b
    JOIN        Genres      g  ON g.genre_id  = b.genre_id
    JOIN        Formats     f  ON f.format_id = b.format_id
    LEFT JOIN   BookAuthors ba ON ba.book_id  = b.book_id
    LEFT JOIN   Authors     a  ON a.author_id = ba.author_id
    WHERE       {where}
    GROUP BY    b.book_id
    ORDER BY    b.date_finished DESC, b.title
"""

# The summary line. It reads Books directly -- no joins -- because joining
# BookAuthors would repeat a co-authored book and inflate every total.
_SUMMARY_SQL = """
    SELECT  COUNT(*)            AS book_count,
            COALESCE(SUM(b.pages), 0) AS total_pages,
            AVG(b.rating)       AS avg_rating,
            AVG(b.pages)        AS avg_pages
    FROM    Books b
    WHERE   {where}
"""


def build_filter(date_from=None, date_to=None, rating_min=None, rating_max=None,
                 genre_id=None, author_id=None, format_ids=None):
    """Turn the submitted filters into a WHERE fragment plus bound parameters.

    Returns (where_sql, params). Only filters the user supplied are added, so
    an empty form means "1 = 1" -- every book.
    """
    clauses = []
    params = {}

    if date_from:
        clauses.append("b.date_finished >= :date_from")
        params["date_from"] = date_from

    if date_to:
        clauses.append("b.date_finished <= :date_to")
        params["date_to"] = date_to

    if rating_min:
        clauses.append("b.rating >= :rating_min")
        params["rating_min"] = rating_min

    if rating_max:
        clauses.append("b.rating <= :rating_max")
        params["rating_max"] = rating_max

    if genre_id:
        clauses.append("b.genre_id = :genre_id")
        params["genre_id"] = genre_id

    if author_id:
        # EXISTS instead of a join: it asks "does this book have that author?"
        # without duplicating the book row, which keeps the totals correct.
        clauses.append(
            "EXISTS (SELECT 1 FROM BookAuthors ba_f "
            "        WHERE ba_f.book_id = b.book_id AND ba_f.author_id = :author_id)"
        )
        params["author_id"] = author_id

    if format_ids:
        # One generated parameter name per ticked check-box.
        names = []
        for i, format_id in enumerate(format_ids):
            name = f"format_{i}"
            names.append(f":{name}")
            params[name] = format_id
        clauses.append(f"b.format_id IN ({', '.join(names)})")

    where_sql = " AND ".join(clauses) if clauses else "1 = 1"
    return where_sql, params


def run_report(**filters):
    """Run the report and return (rows, summary) for the template.

    The report is two SELECTs: the list of books and the totals line. They run
    in ONE transaction on ONE connection. Under REPEATABLE READ (set on the
    engine in db.py), InnoDB takes a snapshot at the first read and the second
    read sees that same snapshot. So if another user adds, edits or deletes a
    book between our two queries, both still describe the same moment and the
    totals always match the rows on screen.

    (If they ran on separate connections, as they did in Stage 2, a delete
    landing between them could show 12 books in the table but "11 books" in
    the totals.)
    """
    where_sql, params = build_filter(**filters)
    with engine.begin() as conn:            # BEGIN ... COMMIT, one snapshot
        rows = conn.execute(text(_ROWS_SQL.format(where=where_sql)), params).mappings().all()
        summary = conn.execute(text(_SUMMARY_SQL.format(where=where_sql)), params).mappings().first()
    return rows, summary
