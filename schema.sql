CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS seeds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    seed TEXT NOT NULL,
    launcher_edition TEXT NOT NULL,
    game_version TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS launcher_editions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    sort_order INTEGER NOT NULL
);

INSERT OR IGNORE INTO launcher_editions (name, sort_order) VALUES
    ('Java', 1),
    ('Bedrock', 2);

CREATE TABLE IF NOT EXISTS game_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    sort_order INTEGER NOT NULL
);

INSERT OR IGNORE INTO game_versions (name, sort_order) VALUES
    ('1.21', 1),
    ('1.20', 2),
    ('1.19', 3);

CREATE TABLE IF NOT EXISTS location_names (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    sort_order INTEGER NOT NULL
);

INSERT OR IGNORE INTO location_names (name, sort_order) VALUES
    ('Ancient City', 1),
    ('Bastion Remnant', 2),
    ('Desert Pyramid', 3),
    ('End City', 4),
    ('Igloo', 5),
    ('Jungle Temple', 6),
    ('Mineshaft', 7),
    ('Nether Fortress', 8),
    ('Ocean Monument', 9),
    ('Pillager Outpost', 10),
    ('Ruined Portal', 11),
    ('Shipwreck', 12),
    ('Spawn', 13),
    ('Stronghold', 14),
    ('Trial Chamber', 15),
    ('Village', 16),
    ('Witch Hut', 17),
    ('Woodland Mansion', 18),
    ('Other Landmark', 19);

INSERT OR IGNORE INTO categories (name) VALUES
    ('Village'),
    ('Structure'),
    ('Biome'),
    ('Survival'),
    ('Speedrun');

CREATE TABLE IF NOT EXISTS seed_categories (
    seed_id INTEGER NOT NULL REFERENCES seeds(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    PRIMARY KEY (seed_id, category_id)
);

CREATE TABLE IF NOT EXISTS seed_locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    seed_id INTEGER NOT NULL REFERENCES seeds(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    z INTEGER NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    approved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_seeds_launcher_version
ON seeds(launcher_edition, game_version);

CREATE INDEX IF NOT EXISTS idx_seeds_user_id
ON seeds(user_id);