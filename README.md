# minecraft-seeds-db

The purpose of the application is to create a simple and user-friendly collection of interesting Minecraft world seeds.
The idea comes from my personal interest in Minecraft, as the game was an important part of my childhood. I'm also a member of the _"builders' guild"_ inside the Minecraft community _(as for me, reaching The End is a secondary goal; the main thing is creating cool builds and structures)_, so I, too, want to have a "stockpile" of places where I can build something nice.

The application just aims to provide a clean and intuitive user interface without advertisements and good UX and accessibility.

## In the app users:

- can share and discover interesting Minecraft seeds they have found themselves or come across online.

- can browse the collection of seeds without registering or logging in.

- can create an account and log in to the application.

- registered users can add new seeds, as well as edit and delete their own entries.

- each seed has its own page displaying the seed number, Minecraft version, game edition (Java or Bedrock), starting biome, and description. Registered users can also add information about interesting locations within a world, including their coordinates (e.g. villages, temples, and other structures).

- users can search for seeds by their seed numbers.

- users can filter seeds with Minecraft version and game edition.

- each registered user's profile page displays the number of seeds they have added and a list of their contributions.

- each seed has a detail page, with edit and delete controls for its owner.

- user profiles show a seed count, join date, and the user's seed posts.

- users can assign one or more database-backed categories to a seed.

- signed-in users can suggest structure locations and coordinates on another user's seed; the seed owner approves or rejects suggestions before they become public.

## Setup

1. Clone the repository and open the project folder.
2. Create and activate a virtual environment:

   ```text
   py -m venv venv
   venv\Scripts\activate
   ```

3. Install Flask:

   ```text
   pip install flask
   ```

4. Start the app:

   ```text
   py app.py
   ```

The application creates `minecraft-seeds-db.sqlite` and initializes the database
from `schema.sql` on startup.

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser.

## SQLite database

The application stores its data in `minecraft-seeds-db.sqlite`.
The database structure is defined in `schema.sql`, including the `users`, `seeds`,
`categories`, `seed_categories`, and `seed_locations` tables.

Use `sqlite3 minecraft-seeds-db.sqlite < schema.sql` to create this DB from the Schema file

On Windows, if `sqlite3` is not recognized as a command, open
[SQLite's download page](https://sqlite.org/download.html), install the SQLite
command-line tools, and make sure the tools directory is on `PATH`.

## Testing the app

1. Click "Create new account" and register a user.
2. Sign in, then click "Add seed" and fill in the form.
3. Edit or delete your seed from its detail page.
4. Use the search box and the edition/version filters on the front page.
5. Register a second user and check that they cannot edit or delete the first user's seeds.
6. Open another user's seed and submit a location suggestion.
7. Sign in as the seed owner and approve or reject the pending location suggestion.
8. Verify that approved locations are visible to all users, while rejected suggestions are removed.
9. Open a user profile and confirm that the join date, seed count, categories, and seed list are displayed.
10. Verify that invalid registration details, coordinates, and seed form values show validation errors.

## Performance test

The data-volume test used an in-memory SQLite database with 100,000 seed
rows. The tested page was a filtered seed listing ordered by seed ID with a
filter on launcher edition and game version, returning 20 rows from page 1001.
Each query was measured 20 times and the average is reported.

| Database index | Average loading time |
| --- | --- |
| Without index | 5.673 ms |
| With `idx_seeds_launcher_version` | 0.736 ms |

The application creates the composite index on `launcher_edition` and
`game_version` during database initialization. It also uses
`idx_seeds_user_id` for filtering a user's seed posts.

The seed listing uses 20-row pagination, so queries only load one page instead
of the full collection.

## Pylint report

The final Pylint report is available in
[`pylint-report.md`](pylint-report.md).

## Kiitos kurssista!
