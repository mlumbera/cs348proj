"""Requirement 1: insert, update and delete rows on the Books table.

Saving a book touches two tables -- Books and BookAuthors -- so each save runs
inside a single transaction (engine.begin()). If the author rows failed to
write we do not want a book left behind with no authors, so either the whole
save commits or none of it does. This is also the transaction example for
Stage 3.
"""

from db import engine, query, query_one
from sqlalchemy import text

# One SELECT drives the Books table on screen. The two joins turn the foreign
# keys into the names the user actually reads, and GROUP_CONCAT flattens the
# many-to-many author rows into one cell per book.
LIST_BOOKS_SQL = """
    SELECT  b.book_id,
            b.title,
            b.pages,
            b.date_finished,
            b.rating,
            g.name AS genre,
            f.name AS format,
            COALESCE(GROUP_CONCAT(a.name ORDER BY a.name SEPARATOR ', '), '') AS authors
    FROM        Books       b
    JOIN        Genres      g  ON g.genre_id   = b.genre_id
    JOIN        Formats     f  ON f.format_id  = b.format_id
    LEFT JOIN   BookAuthors ba ON ba.book_id   = b.book_id
    LEFT JOIN   Authors     a  ON a.author_id  = ba.author_id
    GROUP BY    b.book_id
    ORDER BY    b.date_finished DESC, b.title
"""


def list_books():
    """Every book, newest finish date first, for the Books page table."""
    return query(LIST_BOOKS_SQL)


def get_book(book_id):
    """One book's own columns, for pre-filling the edit form."""
    return query_one(
        """
        SELECT book_id, title, pages, date_finished, rating, genre_id, format_id
        FROM   Books
        WHERE  book_id = :book_id
        """,
        book_id=book_id,
    )


def get_book_author_ids(book_id):
    """The author ids attached to a book, so the right check-boxes are ticked."""
    rows = query(
        "SELECT author_id FROM BookAuthors WHERE book_id = :book_id",
        book_id=book_id,
    )
    return [r["author_id"] for r in rows]


def create_book(title, pages, date_finished, rating, genre_id, format_id, author_ids):
    """INSERT a book and its authorship rows as one unit of work."""
    with engine.begin() as conn:            # BEGIN; commits on exit, rolls back on error
        result = conn.execute(
            text(
                """
                INSERT INTO Books (title, pages, date_finished, rating, genre_id, format_id)
                VALUES (:title, :pages, :date_finished, :rating, :genre_id, :format_id)
                """
            ),
            {
                "title": title,
                "pages": pages,
                "date_finished": date_finished,
                "rating": rating,
                "genre_id": genre_id,
                "format_id": format_id,
            },
        )
        book_id = result.lastrowid
        _replace_authors(conn, book_id, author_ids)
        return book_id


def update_book(book_id, title, pages, date_finished, rating, genre_id, format_id, author_ids):
    """UPDATE a book's columns and rewrite its author list, in one transaction."""
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE Books
                SET    title         = :title,
                       pages         = :pages,
                       date_finished = :date_finished,
                       rating        = :rating,
                       genre_id      = :genre_id,
                       format_id     = :format_id
                WHERE  book_id       = :book_id
                """
            ),
            {
                "book_id": book_id,
                "title": title,
                "pages": pages,
                "date_finished": date_finished,
                "rating": rating,
                "genre_id": genre_id,
                "format_id": format_id,
            },
        )
        # Simpler and safe inside the transaction: clear the old authorship
        # rows and insert the ticked ones, rather than diffing the two sets.
        conn.execute(
            text("DELETE FROM BookAuthors WHERE book_id = :book_id"),
            {"book_id": book_id},
        )
        _replace_authors(conn, book_id, author_ids)


def delete_book(book_id):
    """DELETE a book. BookAuthors rows go with it via ON DELETE CASCADE."""
    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM Books WHERE book_id = :book_id"),
            {"book_id": book_id},
        )


def _replace_authors(conn, book_id, author_ids):
    """Insert one BookAuthors row per ticked author check-box."""
    for author_id in author_ids:
        conn.execute(
            text(
                "INSERT INTO BookAuthors (book_id, author_id) VALUES (:book_id, :author_id)"
            ),
            {"book_id": book_id, "author_id": author_id},
        )
