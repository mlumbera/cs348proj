"""CS348 Project - Reading Log (Flask front end).

Routes are thin: they read the form, call into books.py / report.py / lookups.py
where the SQL lives, and render a template. Keeping the SQL out of the routes is
what makes it possible to walk through the queries one file at a time in the demo.
"""

from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

import books
import lookups
import report

app = Flask(__name__)
app.secret_key = "cs348-reading-log-dev"  # only used to sign flash messages


@app.route("/")
def home():
    return redirect(url_for("books_page"))


# ---------------------------------------------------------------- Requirement 1

@app.route("/books")
def books_page():
    """The Books page: the table of books plus an empty add form."""
    return render_template(
        "books.html",
        rows=books.list_books(),
        genres=lookups.all_genres(),      # these three calls are the
        formats=lookups.all_formats(),    # dynamically built UI lists
        authors=lookups.all_authors(),
        book=None,
        selected_authors=[],
    )


@app.route("/books/<int:book_id>/edit")
def edit_book_page(book_id):
    """The same page, with the form pre-filled from the chosen book."""
    book = books.get_book(book_id)
    if book is None:
        flash(f"No book with id {book_id}.", "error")
        return redirect(url_for("books_page"))
    return render_template(
        "books.html",
        rows=books.list_books(),
        genres=lookups.all_genres(),
        formats=lookups.all_formats(),
        authors=lookups.all_authors(),
        book=book,
        selected_authors=books.get_book_author_ids(book_id),
    )


@app.route("/books/save", methods=["POST"])
def save_book():
    """Handles both insert and update: a book_id in the form means update."""
    fields, error = _read_book_form(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("books_page"))

    book_id = request.form.get("book_id", "").strip()
    if book_id:
        books.update_book(int(book_id), **fields)
        flash(f"Updated “{fields['title']}”.", "ok")
    else:
        books.create_book(**fields)
        flash(f"Added “{fields['title']}”.", "ok")
    return redirect(url_for("books_page"))


@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    books.delete_book(book_id)
    flash("Book deleted.", "ok")
    return redirect(url_for("books_page"))


# ---------------------------------------------------------------- Requirement 2

@app.route("/report")
def report_page():
    """The report page: filter form at the top, results and totals below."""
    # Bound parameters already make injection impossible, but the id and rating
    # filters are still converted to integers here: a value that is not a number
    # is dropped rather than handed to the database to coerce.
    filters = {
        "date_from":  _as_date(request.args.get("date_from")),
        "date_to":    _as_date(request.args.get("date_to")),
        "rating_min": _as_int(request.args.get("rating_min")),
        "rating_max": _as_int(request.args.get("rating_max")),
        "genre_id":   _as_int(request.args.get("genre_id")),
        "author_id":  _as_int(request.args.get("author_id")),
        # getlist returns every ticked format check-box.
        "format_ids": [n for n in (_as_int(v) for v in request.args.getlist("format_ids"))
                       if n is not None] or None,
    }
    rows, summary = report.run_report(**filters)
    return render_template(
        "report.html",
        rows=rows,
        summary=summary,
        genres=lookups.all_genres(),
        formats=lookups.all_formats(),
        authors=lookups.all_authors(),
        selected=filters,
        selected_formats=request.args.getlist("format_ids"),
    )


# ---------------------------------------------------------------------- helpers

def _as_int(value):
    """Return value as an int, or None if it is missing or not a number."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_date(value):
    """Return value as a datetime.date if it is YYYY-MM-DD, otherwise None.

    Without this, MySQL would be handed whatever string was typed and would
    quietly truncate it to its leading date (e.g. "2025-01-01' OR '1'='1"
    compares as 2025-01-01). That is not injection -- the string is still one
    bound value -- but it is confusing, so non-dates are dropped here instead.
    """
    try:
        return date.fromisoformat((value or "").strip())
    except ValueError:
        return None


def _read_book_form(form):
    """Validate and convert the book form. Returns (fields, error_message)."""
    title = form.get("title", "").strip()
    if not title:
        return None, "Title is required."

    try:
        pages = int(form.get("pages", ""))
        rating = int(form.get("rating", ""))
    except ValueError:
        return None, "Pages and rating must be whole numbers."

    if pages <= 0:
        return None, "Pages must be greater than zero."
    if not 1 <= rating <= 5:
        return None, "Rating must be between 1 and 5."

    date_finished = _as_date(form.get("date_finished"))
    if date_finished is None:
        return None, "Date finished must be a valid date."

    genre_id = _as_int(form.get("genre_id"))
    format_id = _as_int(form.get("format_id"))
    if genre_id is None or format_id is None:
        return None, "Genre and format are required."

    return {
        "title": title,
        "pages": pages,
        "date_finished": date_finished,
        "rating": rating,
        "genre_id": genre_id,
        "format_id": format_id,
        "author_ids": [n for n in (_as_int(a) for a in form.getlist("author_ids"))
                       if n is not None],
    }, None


if __name__ == "__main__":
    app.run(debug=True)
