-- CS348 Project - Reading Log
-- Sample data: 8 genres, 4 formats, 25 authors, 37 books.
-- Dates span Jan 2025 - Jul 2026 and ratings span 3-5 so the Stage 2 report
-- filters (date range, rating range, genre, author, format) all have something
-- meaningful to return.

DELETE FROM BookAuthors;
DELETE FROM Books;
DELETE FROM Authors;
DELETE FROM Formats;
DELETE FROM Genres;

INSERT INTO Genres (genre_id, name) VALUES
  (1, 'Fiction'),
  (2, 'Science Fiction'),
  (3, 'Fantasy'),
  (4, 'Mystery'),
  (5, 'Nonfiction'),
  (6, 'Biography'),
  (7, 'History'),
  (8, 'Poetry');

INSERT INTO Formats (format_id, name) VALUES
  (1, 'Hardcover'),
  (2, 'Paperback'),
  (3, 'Ebook'),
  (4, 'Audiobook');

INSERT INTO Authors (author_id, name, country) VALUES
  (1,  'Ursula K. Le Guin',         'United States'),
  (2,  'Kazuo Ishiguro',            'United Kingdom'),
  (3,  'Chimamanda Ngozi Adichie',  'Nigeria'),
  (4,  'Haruki Murakami',           'Japan'),
  (5,  'Gabriel Garcia Marquez',    'Colombia'),
  (6,  'Toni Morrison',             'United States'),
  (7,  'Italo Calvino',             'Italy'),
  (8,  'Jorge Luis Borges',         'Argentina'),
  (9,  'Octavia E. Butler',         'United States'),
  (10, 'Yuval Noah Harari',         'Israel'),
  (11, 'Michelle Obama',            'United States'),
  (12, 'Tara Westover',             'United States'),
  (13, 'Agatha Christie',           'United Kingdom'),
  (14, 'Tana French',               'Ireland'),
  (15, 'Neil Gaiman',               'United Kingdom'),
  (16, 'Terry Pratchett',           'United Kingdom'),
  (17, 'Ted Chiang',                'United States'),
  (18, 'Liu Cixin',                 'China'),
  (19, 'Mary Oliver',               'United States'),
  (20, 'Ocean Vuong',               'United States'),
  (21, 'Svetlana Alexievich',       'Belarus'),
  (22, 'Erik Larson',               'United States'),
  (23, 'Elena Ferrante',            'Italy'),
  (24, 'Zadie Smith',               'United Kingdom'),
  (25, 'Andy Weir',                 'United States');

INSERT INTO Books (book_id, title, pages, date_finished, rating, genre_id, format_id) VALUES
  (1,  'The Left Hand of Darkness',           304, '2025-01-12', 5, 2, 2),
  (2,  'The Dispossessed',                    387, '2025-02-02', 5, 2, 3),
  (3,  'Never Let Me Go',                     288, '2025-01-28', 4, 1, 1),
  (4,  'The Remains of the Day',              258, '2025-03-15', 5, 1, 2),
  (5,  'Klara and the Sun',                   303, '2025-04-04', 3, 2, 3),
  (6,  'Half of a Yellow Sun',                448, '2025-02-20', 5, 1, 1),
  (7,  'Americanah',                          477, '2025-05-11', 4, 1, 4),
  (8,  'Kafka on the Shore',                  505, '2025-03-30', 4, 1, 2),
  (9,  'Norwegian Wood',                      296, '2025-06-08', 3, 1, 3),
  (10, 'One Hundred Years of Solitude',       417, '2025-04-22', 5, 1, 1),
  (11, 'Love in the Time of Cholera',         348, '2025-07-19', 4, 1, 2),
  (12, 'Beloved',                             324, '2025-05-25', 5, 1, 1),
  (13, 'Song of Solomon',                     337, '2025-08-14', 4, 1, 2),
  (14, 'Invisible Cities',                    165, '2025-06-01', 5, 1, 2),
  (15, 'If on a Winter''s Night a Traveler',  260, '2025-09-02', 4, 1, 3),
  (16, 'Ficciones',                           174, '2025-07-07', 5, 1, 2),
  (17, 'Kindred',                             264, '2025-08-30', 5, 2, 3),
  (18, 'Parable of the Sower',                345, '2025-10-05', 4, 2, 4),
  (19, 'Sapiens',                             443, '2025-09-21', 4, 5, 1),
  (20, 'Becoming',                            448, '2025-10-26', 5, 6, 4),
  (21, 'Educated',                            334, '2025-11-09', 5, 6, 1),
  (22, 'And Then There Were None',            272, '2025-11-30', 4, 4, 2),
  (23, 'Murder on the Orient Express',        256, '2026-01-06', 4, 4, 3),
  (24, 'In the Woods',                        429, '2025-12-14', 3, 4, 2),
  (25, 'The Likeness',                        466, '2026-02-01', 4, 4, 3),
  (26, 'Good Omens',                          288, '2026-01-25', 5, 3, 2),
  (27, 'American Gods',                       465, '2026-02-22', 4, 3, 1),
  (28, 'Exhalation',                          350, '2026-03-08', 5, 2, 3),
  (29, 'The Three-Body Problem',              400, '2026-03-29', 4, 2, 1),
  (30, 'Devotions',                           464, '2026-04-12', 5, 8, 1),
  (31, 'On Earth We''re Briefly Gorgeous',    246, '2026-04-26', 4, 1, 4),
  (32, 'Voices from Chernobyl',               236, '2026-05-10', 5, 7, 2),
  (33, 'The Devil in the White City',         447, '2026-05-31', 4, 7, 4),
  (34, 'The Days of Abandonment',             188, '2026-06-07', 4, 1, 2),
  (35, 'White Teeth',                         448, '2026-06-21', 3, 1, 1),
  (36, 'Project Hail Mary',                   476, '2026-07-05', 5, 2, 4),
  (37, 'The Martian',                         369, '2026-07-19', 4, 2, 3);

-- Book 26 (Good Omens) has two authors, which is why BookAuthors exists.
INSERT INTO BookAuthors (book_id, author_id) VALUES
  (1,1),(2,1),(3,2),(4,2),(5,2),(6,3),(7,3),(8,4),(9,4),(10,5),
  (11,5),(12,6),(13,6),(14,7),(15,7),(16,8),(17,9),(18,9),(19,10),(20,11),
  (21,12),(22,13),(23,13),(24,14),(25,14),(26,15),(26,16),(27,15),(28,17),(29,18),
  (30,19),(31,20),(32,21),(33,22),(34,23),(35,24),(36,25),(37,25);
