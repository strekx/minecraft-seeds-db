import re

import categories
import db

SEEDS_PER_PAGE = 20


def get_launcher_editions():
    rows = db.query_database(
        "SELECT name FROM launcher_editions ORDER BY sort_order, id"
    )
    return [row["name"] for row in rows]


def get_game_versions():
    rows = db.query_database(
        "SELECT name FROM game_versions ORDER BY sort_order, id"
    )
    return [row["name"] for row in rows]


def get_location_names():
    rows = db.query_database(
        "SELECT name FROM location_names ORDER BY sort_order, id"
    )
    return [row["name"] for row in rows]


def validate_seed(values):
    errors = []
    launcher_editions = get_launcher_editions()
    game_versions = get_game_versions()
    if not 1 <= len(values["title"]) <= 64:
        errors.append("Seed title must be between 1 and 64 characters.")
    if not 1 <= len(values["seed"]) <= 64:
        errors.append("Seed number must be between 1 and 64 characters.")
    if values["launcher_edition"] not in launcher_editions:
        errors.append(
            "Launcher edition must be one of: "
            + ", ".join(launcher_editions)
            + "."
        )
    if values["game_version"] not in game_versions:
        errors.append("Game version must be one of: " + ", ".join(game_versions) + ".")
    if len(values["description"]) > 500:
        errors.append("Description must be at most 500 characters.")
    category_ids = values.get("category_ids", [])
    valid_category_ids = {
        str(category["id"]) for category in categories.get_categories()
    }
    if not category_ids:
        errors.append("Select at least one category.")
    elif any(category_id not in valid_category_ids for category_id in category_ids):
        errors.append("Select only available categories.")
    return errors


def get_seeds(search_query="", launcher_edition="", game_version="", page=1):
    sql = """SELECT seeds.id, seeds.user_id, seeds.title, seeds.seed,
                    seeds.launcher_edition, seeds.game_version,
                    seeds.description, users.username
             FROM seeds JOIN users ON users.id = seeds.user_id
             WHERE 1 = 1"""
    count_sql = "SELECT COUNT(*) AS result_count FROM seeds WHERE 1 = 1"
    params = []
    if search_query:
        sql += " AND (seeds.title LIKE ? OR seeds.description LIKE ? OR seeds.seed LIKE ?)"
        count_sql += " AND (title LIKE ? OR description LIKE ? OR seed LIKE ?)"
        params += [f"%{search_query}%"] * 3
    if launcher_edition:
        sql += " AND seeds.launcher_edition = ?"
        count_sql += " AND launcher_edition = ?"
        params.append(launcher_edition)
    if game_version:
        sql += " AND seeds.game_version = ?"
        count_sql += " AND game_version = ?"
        params.append(game_version)
    sql += " ORDER BY seeds.id DESC"
    sql += " LIMIT ? OFFSET ?"
    total_count = db.query_database(count_sql, params)[0]["result_count"]
    offset = (max(page, 1) - 1) * SEEDS_PER_PAGE
    return db.query_database(sql, params + [SEEDS_PER_PAGE, offset]), total_count


def get_user_seeds(user_id):
    return db.query_database(
        """SELECT id, user_id, title, seed, launcher_edition, game_version, description
           FROM seeds
           WHERE user_id = ?
           ORDER BY id DESC""",
        [user_id],
    )


def get_seed(seed_id):
    result = db.query_database(
        """SELECT seeds.id, seeds.user_id, seeds.title, seeds.seed,
                  seeds.launcher_edition, seeds.game_version,
                  seeds.description, users.username
           FROM seeds JOIN users ON users.id = seeds.user_id
           WHERE seeds.id = ?""",
        [seed_id],
    )
    return result[0] if result else None


def get_seed_locations(seed_id, include_pending=False):
    sql = """SELECT seed_locations.id, seed_locations.seed_id,
                    seed_locations.user_id, seed_locations.name,
                    seed_locations.x, seed_locations.y, seed_locations.z,
                    seed_locations.description, seed_locations.approved,
                    seed_locations.created_at, users.username
             FROM seed_locations
             JOIN users ON users.id = seed_locations.user_id
             WHERE seed_locations.seed_id = ?"""
    if not include_pending:
        # Only the seed owner should see suggestions awaiting approval.
        sql += " AND seed_locations.approved = 1"
    sql += " ORDER BY seed_locations.id DESC"
    return db.query_database(sql, [seed_id])


def validate_location(values):
    errors = []
    if values["name"] not in get_location_names():
        errors.append("Select a location name from the list.")
    for axis in ("x", "y", "z"):
        if not re.fullmatch(r"-?[0-9]+", values[axis]):
            errors.append(f"{axis.upper()} coordinate must be a whole number.")
            continue
        coordinate = int(values[axis])
        if coordinate < -2147483648 or coordinate > 2147483647:
            errors.append(f"{axis.upper()} coordinate is out of range.")
    if len(values["description"]) > 500:
        errors.append("Location description must be at most 500 characters.")
    return errors


def add_location(seed_id, user_id, values, approved=False):
    db.execute_query(
        """INSERT INTO seed_locations
               (seed_id, user_id, name, x, y, z, description, approved)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            seed_id,
            user_id,
            values["name"],
            int(values["x"]),
            int(values["y"]),
            int(values["z"]),
            values["description"],
            int(approved),
        ],
    )


def moderate_location(seed_id, location_id, approved):
    connection = db.get_database_connection()
    try:
        if approved:
            cursor = connection.execute(
                """UPDATE seed_locations SET approved = 1
                   WHERE id = ? AND seed_id = ? AND approved = 0""",
                [location_id, seed_id],
            )
        else:
            cursor = connection.execute(
                """DELETE FROM seed_locations
                   WHERE id = ? AND seed_id = ? AND approved = 0""",
                [location_id, seed_id],
            )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def add_seed(user_id, values):
    connection = db.get_database_connection()
    try:
        cursor = connection.execute(
            """INSERT INTO seeds
                   (user_id, title, seed, launcher_edition, game_version, description)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                user_id,
                values["title"],
                values["seed"],
                values["launcher_edition"],
                values["game_version"],
                values["description"],
            ],
        )
        seed_id = cursor.lastrowid
        connection.executemany(
            "INSERT INTO seed_categories (seed_id, category_id) VALUES (?, ?)",
            [(seed_id, int(category_id)) for category_id in values["category_ids"]],
        )
        connection.commit()
        return seed_id
    finally:
        connection.close()


def update_seed(seed_id, user_id, values):
    connection = db.get_database_connection()
    try:
        connection.execute(
            """UPDATE seeds
               SET title = ?, seed = ?, launcher_edition = ?, game_version = ?, description = ?
               WHERE id = ? AND user_id = ?""",
            [
                values["title"],
                values["seed"],
                values["launcher_edition"],
                values["game_version"],
                values["description"],
                seed_id,
                user_id,
            ],
        )
        connection.execute("DELETE FROM seed_categories WHERE seed_id = ?", [seed_id])
        connection.executemany(
            "INSERT INTO seed_categories (seed_id, category_id) VALUES (?, ?)",
            [(seed_id, int(category_id)) for category_id in values["category_ids"]],
        )
        connection.commit()
    finally:
        connection.close()


def remove_seed(seed_id, user_id):
    db.execute_query(
        "DELETE FROM seeds WHERE id = ? AND user_id = ?",
        [seed_id, user_id],
    )
