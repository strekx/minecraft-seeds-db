from werkzeug.security import generate_password_hash, check_password_hash

import db


def validate_user_registration(username, password1, password2):
    errors = []
    if not 1 <= len(username) <= 32:
        errors.append("Username must be between 1 and 32 characters.")
    if username and (not username.isascii() or not username.isalnum()):
        errors.append("Username can contain only English letters and numbers.")
    if not 4 <= len(password1) <= 64:
        errors.append("Password must be between 4 and 64 characters.")
    if password1 != password2:
        errors.append("Passwords do not match.")
    return errors


def create_user(username, password1):
    password_hash = generate_password_hash(password1)
    sql = """INSERT INTO users (username, password, joined_at)
             VALUES (?, ?, CURRENT_TIMESTAMP)"""
    db.execute_query(sql, [username, password_hash])


def check_login(username, password):
    sql = "SELECT id, username, password FROM users WHERE username = ?"
    result = db.query_database(sql, [username])
    if result and check_password_hash(result[0]["password"], password):
        return result[0]
    return None


def get_profile(user_id):
    result = db.query_database(
        """SELECT users.id, users.username, users.joined_at,
                  COUNT(seeds.id) AS seed_count
           FROM users
           LEFT JOIN seeds ON seeds.user_id = users.id
           WHERE users.id = ?
           GROUP BY users.id""",
        [user_id],
    )
    return result[0] if result else None


def get_user_seeds(user_id):
    return db.query_database(
        """SELECT id, user_id, title, seed, launcher_edition, game_version, description
           FROM seeds
           WHERE user_id = ?
           ORDER BY id DESC""",
        [user_id],
    )