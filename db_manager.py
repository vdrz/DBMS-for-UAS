"""
Слой доступа к данным (Data Access Layer).
Инкапсулирует SQL и предоставляет удобные Python-методы.
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "bas.db"


class DBManager:
    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ---------- УНИВЕРСАЛЬНЫЕ МЕТОДЫ ----------
    def execute(self, sql: str, params: tuple = ()) -> int:
        with self._conn() as c:
            cur = c.execute(sql, params)
            return cur.lastrowid

    def fetch_all(self, sql: str, params: tuple = ()):
        with self._conn() as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]

    def fetch_one(self, sql: str, params: tuple = ()):
        with self._conn() as c:
            row = c.execute(sql, params).fetchone()
            return dict(row) if row else None

    # ---------- СПРАВОЧНИКИ ----------
    def add_category(self, name, description=""):
        return self.execute(
            "INSERT INTO categories(name, description) VALUES (?,?)",
            (name, description))

    def get_categories(self):
        return self.fetch_all("SELECT * FROM categories ORDER BY name")

    def add_manufacturer(self, name, country="", website=""):
        return self.execute(
            "INSERT INTO manufacturers(name, country, website) VALUES (?,?,?)",
            (name, country, website))

    def get_manufacturers(self):
        return self.fetch_all("SELECT * FROM manufacturers ORDER BY name")

    def add_supplier(self, name, contact_person="", phone="", email="", address=""):
        return self.execute(
            "INSERT INTO suppliers(name, contact_person, phone, email, address) "
            "VALUES (?,?,?,?,?)",
            (name, contact_person, phone, email, address))

    def get_suppliers(self):
        return self.fetch_all("SELECT * FROM suppliers ORDER BY name")

    # ---------- КОМПЛЕКТУЮЩИЕ ----------
    def add_component(self, part_number, name, category_id, manufacturer_id,
                      supplier_id=None, description="", unit="шт",
                      quantity=0, min_quantity=0, price=0.0, weight_g=None):
        return self.execute("""
            INSERT INTO components
              (part_number, name, category_id, manufacturer_id, supplier_id,
               description, unit, quantity, min_quantity, price, weight_g)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (part_number, name, category_id, manufacturer_id, supplier_id,
              description, unit, quantity, min_quantity, price, weight_g))

    def update_component(self, component_id, **fields):
        if not fields:
            return
        allowed = {"part_number", "name", "category_id", "manufacturer_id",
                   "supplier_id", "description", "unit", "quantity",
                   "min_quantity", "price", "weight_g"}
        keys = [k for k in fields if k in allowed]
        if not keys:
            return
        sql = "UPDATE components SET " + ", ".join(f"{k}=?" for k in keys) + " WHERE id=?"
        params = tuple(fields[k] for k in keys) + (component_id,)
        self.execute(sql, params)

    def delete_component(self, component_id):
        self.execute("DELETE FROM components WHERE id=?", (component_id,))

    def get_components(self, search="", category_id=None):
        sql = """
            SELECT c.*,
                   cat.name  AS category_name,
                   m.name    AS manufacturer_name,
                   s.name    AS supplier_name
            FROM components c
            LEFT JOIN categories    cat ON c.category_id     = cat.id
            LEFT JOIN manufacturers m   ON c.manufacturer_id = m.id
            LEFT JOIN suppliers     s   ON c.supplier_id     = s.id
            WHERE 1=1
        """
        params = []
        if search:
            sql += " AND (c.name LIKE ? OR c.part_number LIKE ?)"
            params += [f"%{search}%", f"%{search}%"]
        if category_id:
            sql += " AND c.category_id = ?"
            params.append(category_id)
        sql += " ORDER BY c.name"
        return self.fetch_all(sql, tuple(params))

    def get_component(self, component_id):
        return self.fetch_one("SELECT * FROM components WHERE id=?", (component_id,))

    def low_stock(self):
        return self.fetch_all(
            "SELECT * FROM components WHERE quantity <= min_quantity ORDER BY name")

    # ---------- ХАРАКТЕРИСТИКИ (EAV) ----------
    def add_spec(self, component_id, spec_name, spec_value, spec_unit=""):
        return self.execute(
            "INSERT INTO component_specs(component_id, spec_name, spec_value, spec_unit) "
            "VALUES (?,?,?,?)", (component_id, spec_name, spec_value, spec_unit))

    def get_specs(self, component_id):
        return self.fetch_all(
            "SELECT * FROM component_specs WHERE component_id=?", (component_id,))

    # ---------- ДВИЖЕНИЕ ПО СКЛАДУ ----------
    def move_stock(self, component_id, operation, quantity, comment=""):
        """operation: 'IN' | 'OUT' | 'ADJUST'"""
        assert operation in ("IN", "OUT", "ADJUST")
        with self._conn() as c:
            comp = c.execute("SELECT quantity FROM components WHERE id=?",
                             (component_id,)).fetchone()
            if not comp:
                raise ValueError("Комплектующее не найдено")
            qty = comp["quantity"]
            if operation == "IN":
                new_qty = qty + quantity
            elif operation == "OUT":
                new_qty = qty - quantity
                if new_qty < 0:
                    raise ValueError("Недостаточно на складе")
            else:  # ADJUST — установить точное значение
                new_qty = quantity
            c.execute("UPDATE components SET quantity=? WHERE id=?",
                      (new_qty, component_id))
            c.execute("""
                INSERT INTO stock_movements(component_id, operation, quantity, comment)
                VALUES (?,?,?,?)
            """, (component_id, operation, quantity, comment))

    def get_movements(self, component_id=None, limit=100):
        if component_id:
            return self.fetch_all("""
                SELECT sm.*, c.name AS component_name
                FROM stock_movements sm
                JOIN components c ON sm.component_id = c.id
                WHERE sm.component_id = ?
                ORDER BY sm.moved_at DESC LIMIT ?
            """, (component_id, limit))
        return self.fetch_all("""
            SELECT sm.*, c.name AS component_name
            FROM stock_movements sm
            JOIN components c ON sm.component_id = c.id
            ORDER BY sm.moved_at DESC LIMIT ?
        """, (limit,))

    # ---------- ПРОЕКТЫ ----------
    def add_project(self, name, description=""):
        return self.execute(
            "INSERT INTO projects(name, description) VALUES (?,?)",
            (name, description))

    def get_projects(self):
        return self.fetch_all("SELECT * FROM projects ORDER BY name")

    def add_component_to_project(self, project_id, component_id, quantity=1):
        self.execute("""
            INSERT INTO project_components(project_id, component_id, quantity)
            VALUES (?,?,?)
            ON CONFLICT(project_id, component_id)
            DO UPDATE SET quantity = quantity + excluded.quantity
        """, (project_id, component_id, quantity))

    def get_project_bom(self, project_id):
        return self.fetch_all("""
            SELECT pc.quantity, c.id, c.part_number, c.name, c.price,
                   (pc.quantity * c.price) AS total
            FROM project_components pc
            JOIN components c ON pc.component_id = c.id
            WHERE pc.project_id = ?
            ORDER BY c.name
        """, (project_id,))

    # ---------- СТАТИСТИКА ----------
    def get_stats(self):
        total = self.fetch_one("SELECT COUNT(*) AS n, SUM(quantity*price) AS cost FROM components")
        cats  = self.fetch_all("""
            SELECT cat.name, COUNT(c.id) AS cnt, COALESCE(SUM(c.quantity),0) AS qty
            FROM categories cat
            LEFT JOIN components c ON c.category_id = cat.id
            GROUP BY cat.id ORDER BY cnt DESC
        """)
        return {"total_items": total["n"], "total_cost": total["cost"] or 0,
                "by_category": cats}