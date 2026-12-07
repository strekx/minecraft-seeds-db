import db


def get_categories():
    return db.query_database("SELECT id, name FROM categories ORDER BY name")


def get_seed_categories(seed_id):
    return db.query_database(
        """SELECT categories.id, categories.name
           FROM categories
           JOIN seed_categories ON seed_categories.category_id = categories.id
           WHERE seed_categories.seed_id = ?
           ORDER BY categories.name""",
        [seed_id],
    )
