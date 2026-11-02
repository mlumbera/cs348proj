"""The queries that build the user interface.

Stage 2 deliverable (c) requires every drop-down and check-box list to be built
from the database rather than hard-coded in the HTML. All four of those queries
live here, in one file, so they are easy to point at during the demo.

Each function returns rows that a Jinja template loops over to emit <option>
or <input type="checkbox"> elements. Adding a genre to the Genres table makes it
appear in the UI on the next page load, with no code change.
"""

from db import query


def all_genres():
    """Genre drop-down on the Books form and on the report filters."""
    return query("SELECT genre_id, name FROM Genres ORDER BY name")


def all_formats():
    """Format drop-down on the Books form; check-box list on the report filters."""
    return query("SELECT format_id, name FROM Formats ORDER BY name")


def all_authors():
    """Author check-boxes on the Books form; author drop-down on the report."""
    return query("SELECT author_id, name, country FROM Authors ORDER BY name")


# Note on the rating control: rating is not reference data, it is a fixed 1-5
# domain that the Books table enforces with a CHECK constraint, so the form
# renders it as a plain 1-5 select. The lists the assignment asks to be built
# dynamically -- genres, formats, authors -- all come from the queries above.
