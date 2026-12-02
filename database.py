import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

# Дозволені варіанти сортування у SQL (захист від SQL-ін'єкцій)
SORT_OPTIONS = {
    "newest": "id DESC",
    "oldest": "id ASC",
    "name_asc": "name COLLATE NOCASE ASC",
    "episodes_desc": "episodes_count DESC"
}


# Підключення до бази даних із доступом до полів за назвами
def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# Створення таблиць бази даних та початкове наповнення
def create_database():
    connection = get_connection()
    cursor = connection.cursor()

    # Основна таблиця збережених персонажів
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saved_characters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id INTEGER UNIQUE,
            name TEXT NOT NULL,
            status TEXT NOT NULL,
            species TEXT NOT NULL,
            gender TEXT DEFAULT 'Unknown',
            origin TEXT DEFAULT 'Unknown',
            location TEXT DEFAULT 'Unknown',
            image_url TEXT DEFAULT '',
            episodes_count INTEGER DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # Додаткова таблиця для історії пошукових запитів
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query_name TEXT DEFAULT '',
            query_status TEXT DEFAULT '',
            results_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # Початкові записи при першому запуску
    cursor.execute("SELECT COUNT(*) FROM saved_characters")
    if cursor.fetchone()[0] == 0:
        initial_characters = [
            (
                3,
                "Summer Smith",
                "Alive",
                "Human",
                "Female",
                "Earth (Replacement Dimension)",
                "Earth (Replacement Dimension)",
                "https://rickandmortyapi.com/api/character/avatar/3.jpeg",
                42,
                "Старша сестра Морті, часто бере участь у пригодах."
            ),
            (
                47,
                "Birdperson",
                "Dead",
                "Alien",
                "Male",
                "Bird World",
                "Planet Squanch",
                "https://rickandmortyapi.com/api/character/avatar/47.jpeg",
                4,
                "Найкращий друг Ріка Санчеза."
            ),
            (
                265,
                "Pickle Rick",
                "Alive",
                "Human",
                "Male",
                "Earth (Replacement Dimension)",
                "Earth (Replacement Dimension)",
                "https://rickandmortyapi.com/api/character/avatar/265.jpeg",
                1,
                "Рік, який перетворив себе на огірок."
            )
        ]
        cursor.executemany("""
            INSERT OR IGNORE INTO saved_characters (
                external_id, name, status, species, gender,
                origin, location, image_url, episodes_count, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, initial_characters)

    connection.commit()
    connection.close()


# Пошук і фільтрація збережених персонажів засобами SQL
def search_saved_characters(query: str = "", status: str = "", sort_by: str = "newest"):
    connection = get_connection()
    cursor = connection.cursor()

    sql = """
        SELECT id, external_id, name, status, species, gender,
               origin, location, image_url, episodes_count, notes, created_at
        FROM saved_characters
        WHERE 1=1
    """
    params = []

    if query:
        pattern = f"%{query}%"
        sql += " AND (name LIKE ? OR species LIKE ? OR location LIKE ?)"
        params.extend([pattern, pattern, pattern])

    if status:
        sql += " AND LOWER(status) = LOWER(?)"
        params.append(status)

    order_clause = SORT_OPTIONS.get(sort_by, "id DESC")
    sql += f" ORDER BY {order_clause}"

    cursor.execute(sql, tuple(params))
    rows = cursor.fetchall()
    connection.close()
    return rows


# Отримання одного збереженого персонажа за внутрішнім ID
def get_character_by_id(char_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, external_id, name, status, species, gender,
               origin, location, image_url, episodes_count, notes, created_at
        FROM saved_characters
        WHERE id = ?
    """, (char_id,))
    row = cursor.fetchone()
    connection.close()
    return row


# Пошук персонажа за зовнішнім ID (для перевірки дублікатів)
def get_character_by_external_id(external_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, external_id, name, status, species, gender,
               origin, location, image_url, episodes_count, notes, created_at
        FROM saved_characters
        WHERE external_id = ?
    """, (external_id,))
    row = cursor.fetchone()
    connection.close()
    return row


# Додавання персонажа до бази даних
def add_character(
    external_id,
    name: str,
    status: str,
    species: str,
    gender: str = "Unknown",
    origin: str = "Unknown",
    location: str = "Unknown",
    image_url: str = "",
    episodes_count: int = 0,
    notes: str = ""
) -> int:
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO saved_characters (
            external_id, name, status, species, gender,
            origin, location, image_url, episodes_count, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        external_id, name, status, species, gender,
        origin, location, image_url, episodes_count, notes
    ))
    connection.commit()
    new_id = cursor.lastrowid
    connection.close()
    return new_id


# Оновлення даних збереженого персонажа
def update_character(
    char_id: int,
    name: str,
    status: str,
    species: str,
    location: str,
    notes: str
) -> bool:
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        UPDATE saved_characters
        SET name = ?, status = ?, species = ?, location = ?, notes = ?
        WHERE id = ?
    """, (name, status, species, location, notes, char_id))
    connection.commit()
    updated = cursor.rowcount > 0
    connection.close()
    return updated


# Видалення збереженого персонажа за ID
def delete_character(char_id: int) -> bool:
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM saved_characters WHERE id = ?", (char_id,))
    connection.commit()
    deleted = cursor.rowcount > 0
    connection.close()
    return deleted


# Додавання запису до історії пошуку
def add_search_history(query_name: str, query_status: str, results_count: int):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO search_history (query_name, query_status, results_count)
        VALUES (?, ?, ?)
    """, (query_name, query_status, results_count))
    connection.commit()
    connection.close()


# Отримання історії пошукових запитів
def get_search_history():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, query_name, query_status, results_count, created_at
        FROM search_history
        ORDER BY id DESC
    """)
    rows = cursor.fetchall()
    connection.close()
    return rows


# Очищення історії пошуку
def clear_search_history():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM search_history")
    connection.commit()
    connection.close()
