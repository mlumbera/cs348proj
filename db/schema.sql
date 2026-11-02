-- CS348 Project - Reading Log
-- Stage 2 database design: 5 tables, MySQL 8+/9 (InnoDB).
--
-- Design notes (for the demo):
--   * Genres and Formats are small lookup tables. They exist so the UI can
--     populate its dropdowns from the database instead of hard-coding values,
--     and so a genre/format name is stored once rather than repeated on every
--     book row.
--   * Books is the main table: one row = one book the user has finished.
--   * A book can have more than one author and an author can write more than
--     one book, so BookAuthors resolves that many-to-many relationship with a
--     composite primary key.

DROP TABLE IF EXISTS BookAuthors;
DROP TABLE IF EXISTS Books;
DROP TABLE IF EXISTS Authors;
DROP TABLE IF EXISTS Formats;
DROP TABLE IF EXISTS Genres;

CREATE TABLE Genres (
    genre_id INT AUTO_INCREMENT PRIMARY KEY,
    name     VARCHAR(60) NOT NULL UNIQUE
) ENGINE = InnoDB;

CREATE TABLE Formats (
    format_id INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(30) NOT NULL UNIQUE
) ENGINE = InnoDB;

CREATE TABLE Authors (
    author_id INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(120) NOT NULL,
    country   VARCHAR(60)
) ENGINE = InnoDB;

CREATE TABLE Books (
    book_id       INT AUTO_INCREMENT PRIMARY KEY,
    title         VARCHAR(200) NOT NULL,
    pages         INT          NOT NULL,
    date_finished DATE         NOT NULL,
    rating        TINYINT      NOT NULL,
    genre_id      INT          NOT NULL,
    format_id     INT          NOT NULL,

    -- A rating is 1-5 stars and a book has at least one page. Enforcing this
    -- in the schema means bad data cannot get in even if the form is bypassed.
    CONSTRAINT chk_books_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT chk_books_pages  CHECK (pages > 0),

    -- RESTRICT: a genre or format that is still used by a book cannot be
    -- deleted, because that would leave the book without one.
    CONSTRAINT fk_books_genre  FOREIGN KEY (genre_id)  REFERENCES Genres(genre_id)   ON DELETE RESTRICT,
    CONSTRAINT fk_books_format FOREIGN KEY (format_id) REFERENCES Formats(format_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE BookAuthors (
    book_id   INT NOT NULL,
    author_id INT NOT NULL,

    -- The composite key is the whole row: it stops the same author from being
    -- attached to the same book twice.
    PRIMARY KEY (book_id, author_id),

    -- CASCADE: deleting a book should also remove its authorship rows, since
    -- they describe that book and mean nothing without it.
    CONSTRAINT fk_ba_book   FOREIGN KEY (book_id)   REFERENCES Books(book_id)     ON DELETE CASCADE,
    CONSTRAINT fk_ba_author FOREIGN KEY (author_id) REFERENCES Authors(author_id) ON DELETE CASCADE
) ENGINE = InnoDB;
