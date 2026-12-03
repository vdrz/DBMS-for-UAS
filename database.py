"""
Модуль создания базы данных СУБД комплектующих БАС.
Схема: нормализованная, с внешними ключами и индексами.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "bas.db"


def create_database():
    """Создает БД и все таблицы, если их нет."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # --- Справочник категорий комплектующих ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            description TEXT
        )
    """)

    # --- Справочник производителей ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS manufacturers (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE,
            country TEXT,
            website TEXT
        )
    """)

    # --- Поставщики ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            contact_person TEXT,
            phone       TEXT,
            email       TEXT,
            address     TEXT
        )
    """)

    # --- Комплектующие (основная таблица) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS components (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            part_number     TEXT NOT NULL UNIQUE,      -- артикул
            name            TEXT NOT NULL,
            category_id     INTEGER NOT NULL,
            manufacturer_id INTEGER NOT NULL,
            supplier_id     INTEGER,
            description     TEXT,
            unit            TEXT DEFAULT 'шт',         -- единица измерения
            quantity        INTEGER DEFAULT 0,         -- остаток на складе
            min_quantity    INTEGER DEFAULT 0,         -- минимальный запас
            price           REAL DEFAULT 0.0,          -- цена за единицу
            weight_g        REAL,                      -- масса в граммах
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at      TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id)     REFERENCES categories(id),
            FOREIGN KEY (manufacturer_id) REFERENCES manufacturers(id),
            FOREIGN KEY (supplier_id)     REFERENCES suppliers(id)
        )
    """)

    # --- Характеристики (гибкая модель EAV для разных типов) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS component_specs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            component_id INTEGER NOT NULL,
            spec_name    TEXT NOT NULL,     -- например "напряжение", "тяга"
            spec_value   TEXT NOT NULL,
            spec_unit    TEXT,
            FOREIGN KEY (component_id) REFERENCES components(id) ON DELETE CASCADE
        )
    """)

    # --- История операций (журнал прихода/расхода) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            component_id INTEGER NOT NULL,
            operation    TEXT NOT NULL CHECK(operation IN ('IN','OUT','ADJUST')),
            quantity     INTEGER NOT NULL,
            comment      TEXT,
            moved_at     TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (component_id) REFERENCES components(id)
        )
    """)

    # --- Проекты (БАС, в которых используются комплектующие) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            description TEXT,
            status      TEXT DEFAULT 'active'
        )
    """)

    # --- Связь комплектующих с проектами (BOM) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS project_components (
            project_id   INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            quantity     INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (project_id, component_id),
            FOREIGN KEY (project_id)   REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (component_id) REFERENCES components(id) ON DELETE CASCADE
        )
    """)

    # --- Индексы для ускорения выборок ---
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comp_category ON components(category_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comp_manufacturer ON components(manufacturer_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comp_supplier ON components(supplier_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_specs_component ON component_specs(component_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_mov_component ON stock_movements(component_id)")

    # --- Триггер обновления updated_at ---
    cur.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_components_updated
        AFTER UPDATE ON components
        FOR EACH ROW
        BEGIN
            UPDATE components SET updated_at = CURRENT_TIMESTAMP
            WHERE id = OLD.id;
        END
    """)

    conn.commit()
    conn.close()
    print(f"[OK] База данных создана: {DB_PATH}")


if __name__ == "__main__":
    create_database()