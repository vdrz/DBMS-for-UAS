"""
Графический интерфейс СУБД комплектующих БАС.
Многооконный интерфейс с вкладками и диалогами.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from db_manager import DBManager

CATEGORY_HINTS = ["Моторы", "Пропеллеры", "ESC", "Полетные контроллеры",
                  "Аккумуляторы", "Рамы", "Приемники", "Камеры", "Прочее"]


class BASApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("СУБД комплектующих БАС")
        self.geometry("1150x680")
        self.db = DBManager()
        self._build_ui()
        self.refresh_all()

    # ---------- Построение UI ----------
    def _build_ui(self):
        # Верхняя панель поиска
        top = ttk.Frame(self, padding=5)
        top.pack(fill="x")
        ttk.Label(top, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_components())
        ttk.Entry(top, textvariable=self.search_var, width=30).pack(side="left", padx=5)
        ttk.Label(top, text="Категория:").pack(side="left", padx=(20, 2))
        self.filter_cat = ttk.Combobox(top, state="readonly", width=20)
        self.filter_cat.bind("<<ComboboxSelected>>", lambda _: self.refresh_components())
        self.filter_cat.pack(side="left")
        ttk.Button(top, text="Низкий запас", command=self.show_low_stock).pack(side="right", padx=4)
        ttk.Button(top, text="Обновить", command=self.refresh_all).pack(side="right", padx=4)

        # Notebook вкладок
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)

        self.tab_components = ttk.Frame(self.notebook)
        self.tab_suppliers  = ttk.Frame(self.notebook)
        self.tab_projects   = ttk.Frame(self.notebook)
        self.tab_stats      = ttk.Frame(self.notebook)
        self.tab_journal    = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_components, text="Комплектующие")
        self.notebook.add(self.tab_suppliers,  text="Справочники")
        self.notebook.add(self.tab_projects,   text="Проекты (BOM)")
        self.notebook.add(self.tab_journal,    text="Журнал движения")
        self.notebook.add(self.tab_stats,      text="Статистика")

        self._build_components_tab()
        self._build_suppliers_tab()
        self._build_projects_tab()
        self._build_journal_tab()
        self._build_stats_tab()

    # ---------- Вкладка "Комплектующие" ----------
    def _build_components_tab(self):
        f = self.tab_components
        cols = ("id", "part_number", "name", "category", "manufacturer",
                "quantity", "min_quantity", "price", "supplier")
        headers = ("ID", "Артикул", "Название", "Категория", "Производитель",
                   "Кол-во", "Мин.", "Цена", "Поставщик")
        widths = (40, 100, 220, 110, 120, 60, 60, 80, 120)

        frame = ttk.Frame(f)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c, h, w in zip(cols, headers, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("low", background="#ffe0e0")
        self.tree.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)

        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=4)
        ttk.Button(btns, text="Добавить", command=self.add_component_dialog).pack(side="left", padx=2)
        ttk.Button(btns, text="Изменить", command=self.edit_component_dialog).pack(side="left", padx=2)
        ttk.Button(btns, text="Удалить", command=self.delete_component).pack(side="left", padx=2)
        ttk.Button(btns, text="Приход/Расход", command=self.stock_movement_dialog).pack(side="left", padx=2)
        ttk.Button(btns, text="Характеристики", command=self.specs_dialog).pack(side="left", padx=2)
        self.tree.bind("<Double-1>", lambda _: self.edit_component_dialog())

    # ---------- Вкладка "Справочники" ----------
    def _build_suppliers_tab(self):
        f = self.tab_suppliers
        cols = ("id", "name", "contact_person", "phone", "email", "address")
        headers = ("ID", "Название", "Контакт", "Телефон", "Email", "Адрес")
        self.supp_tree = ttk.Treeview(f, columns=cols, show="headings")
        for c, h in zip(cols, headers):
            self.supp_tree.heading(c, text=h)
            self.supp_tree.column(c, width=130 if c != "id" else 40)
        self.supp_tree.pack(fill="both", expand=True)

        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=4)
        ttk.Button(btns, text="+ Поставщик", command=self.add_supplier_dialog).pack(side="left", padx=2)
        ttk.Button(btns, text="+ Категория", command=self.add_category_dialog).pack(side="left", padx=2)
        ttk.Button(btns, text="+ Производитель", command=self.add_manufacturer_dialog).pack(side="left", padx=2)

    # ---------- Вкладка "Проекты" ----------
    def _build_projects_tab(self):
        f = self.tab_projects
        left = ttk.Frame(f)
        left.pack(side="left", fill="y", padx=4, pady=4)

        ttk.Label(left, text="Проекты:").pack(anchor="w")
        self.proj_list = tk.Listbox(left, width=28, height=20)
        self.proj_list.pack(fill="y", expand=True)
        self.proj_list.bind("<<ListboxSelect>>", self._on_project_select)

        ttk.Button(left, text="+ Новый проект", command=self.add_project_dialog).pack(fill="x", pady=2)
        ttk.Button(left, text="+ Добавить комплектующее", command=self.add_to_project_dialog).pack(fill="x", pady=2)

        right = ttk.Frame(f)
        right.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        ttk.Label(right, text="Состав (BOM):").pack(anchor="w")
        cols = ("part_number", "name", "quantity", "price", "total")
        headers = ("Артикул", "Название", "Кол-во", "Цена", "Сумма")
        self.bom_tree = ttk.Treeview(right, columns=cols, show="headings")
        for c, h in zip(cols, headers):
            self.bom_tree.heading(c, text=h)
            self.bom_tree.column(c, width=120)
        self.bom_tree.pack(fill="both", expand=True)
        self.proj_total = ttk.Label(right, text="Итого: 0.00", font=("Arial", 10, "bold"))
        self.proj_total.pack(anchor="e", pady=4)

    # ---------- Вкладка "Журнал" ----------
    def _build_journal_tab(self):
        f = self.tab_journal
        cols = ("moved_at", "component_name", "operation", "quantity", "comment")
        headers = ("Дата", "Комплектующее", "Операция", "Кол-во", "Комментарий")
        self.journal_tree = ttk.Treeview(f, columns=cols, show="headings")
        for c, h in zip(cols, headers):
            self.journal_tree.heading(c, text=h)
            self.journal_tree.column(c, width=160)
        self.journal_tree.pack(fill="both", expand=True)

    # ---------- Вкладка "Статистика" ----------
    def _build_stats_tab(self):
        f = self.tab_stats
        self.stats_label = ttk.Label(f, text="", font=("Arial", 11))
        self.stats_label.pack(anchor="w", padx=10, pady=10)
        cols = ("category", "count", "quantity")
        headers = ("Категория", "Позиций", "Всего на складе")
        self.stats_tree = ttk.Treeview(f, columns=cols, show="headings")
        for c, h in zip(cols, headers):
            self.stats_tree.heading(c, text=h)
            self.stats_tree.column(c, width=180)
        self.stats_tree.pack(fill="both", expand=True, padx=10, pady=10)

    # ---------- Обновление данных ----------
    def refresh_all(self):
        self.refresh_components()
        self.refresh_suppliers()
        self.refresh_projects()
        self.refresh_journal()
        self.refresh_stats()
        cats = ["Все"] + [c["name"] for c in self.db.get_categories()]
        self.filter_cat["values"] = cats
        if not self.filter_cat.get():
            self.filter_cat.current(0)

    def refresh_components(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        cat_name = self.filter_cat.get() if hasattr(self, "filter_cat") else "Все"
        cat_id = None
        if cat_name and cat_name != "Все":
            for c in self.db.get_categories():
                if c["name"] == cat_name:
                    cat_id = c["id"]
                    break
        rows = self.db.get_components(self.search_var.get(), cat_id)
        for r in rows:
            low = r["quantity"] <= r["min_quantity"]
            tags = ("low",) if low else ()
            self.tree.insert("", "end", iid=r["id"], tags=tags, values=(
                r["id"], r["part_number"], r["name"], r["category_name"],
                r["manufacturer_name"], r["quantity"], r["min_quantity"],
                f"{r['price']:.2f}", r["supplier_name"] or ""))

    def refresh_suppliers(self):
        for i in self.supp_tree.get_children():
            self.supp_tree.delete(i)
        for s in self.db.get_suppliers():
            self.supp_tree.insert("", "end", values=(
                s["id"], s["name"], s["contact_person"],
                s["phone"], s["email"], s["address"]))

    def refresh_projects(self):
        self.proj_list.delete(0, "end")
        self._projects = self.db.get_projects()
        for p in self._projects:
            self.proj_list.insert("end", p["name"])

    def refresh_journal(self):
        for i in self.journal_tree.get_children():
            self.journal_tree.delete(i)
        for m in self.db.get_movements(limit=200):
            self.journal_tree.insert("", "end", values=(
                m["moved_at"], m["component_name"], m["operation"],
                m["quantity"], m["comment"] or ""))

    def refresh_stats(self):
        for i in self.stats_tree.get_children():
            self.stats_tree.delete(i)
        st = self.db.get_stats()
        self.stats_label.config(
            text=f"Всего позиций: {st['total_items']}    "
                 f"Общая стоимость склада: {st['total_cost']:,.2f} ₽")
        for r in st["by_category"]:
            self.stats_tree.insert("", "end", values=(r["name"], r["cnt"], r["qty"]))

    # ---------- Диалоги ----------
    def _dialog_entries(self, title, fields, initial=None):
        """Универсальное модальное окно с полями. Возвращает dict или None."""
        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.grab_set()
        vars_ = {}
        initial = initial or {}
        for i, (key, label) in enumerate(fields):
            ttk.Label(win, text=label).grid(row=i, column=0, sticky="e", padx=6, pady=4)
            var = tk.StringVar(value=str(initial.get(key, "")) if initial.get(key) is not None else "")
            vars_[key] = var
            ttk.Entry(win, textvariable=var, width=35).grid(row=i, column=1, padx=6, pady=4)
        result = {}

        def ok():
            for k, v in vars_.items():
                result[k] = v.get().strip()
            win.destroy()

        def cancel():
            win.destroy()

        btns = ttk.Frame(win)
        btns.grid(row=len(fields), column=0, columnspan=2, pady=10)
        ttk.Button(btns, text="OK", command=ok).pack(side="left", padx=4)
        ttk.Button(btns, text="Отмена", command=cancel).pack(side="left", padx=4)
        win.wait_window()
        return result if result else None

    def _choose(self, title, items, label_key="name"):
        """Модальный выбор из списка. Возвращает выбранный dict."""
        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.grab_set()
        win.geometry("320x260")
        lb = tk.Listbox(win)
        lb.pack(fill="both", expand=True, padx=6, pady=6)
        for it in items:
            lb.insert("end", it[label_key])
        chosen = {"value": None}

        def ok():
            sel = lb.curselection()
            if sel:
                chosen["value"] = items[sel[0]]
            win.destroy()

        ttk.Button(win, text="Выбрать", command=ok).pack(pady=4)
        win.wait_window()
        return chosen["value"]

    # ---------- Действия: комплектующие ----------
    def add_component_dialog(self):
        cats = self.db.get_categories()
        mans = self.db.get_manufacturers()
        if not cats or not mans:
            messagebox.showwarning("Внимание",
                "Сначала добавьте хотя бы одну категорию и производителя\n"
                "(вкладка «Справочники»).")
            return
        cat = self._choose("Выберите категорию", cats)
        if not cat:
            return
        man = self._choose("Выберите производителя", mans)
        if not man:
            return
        suppliers = self.db.get_suppliers()
        supplier_id = None
        if suppliers:
            sup = self._choose("Выберите поставщика (или Отмена)", suppliers)
            supplier_id = sup["id"] if sup else None

        data = self._dialog_entries("Новое комплектующее", [
            ("part_number", "Артикул"),
            ("name", "Название"),
            ("description", "Описание"),
            ("unit", "Ед. изм."),
            ("quantity", "Количество"),
            ("min_quantity", "Мин. запас"),
            ("price", "Цена"),
            ("weight_g", "Масса (г)"),
        ], initial={"unit": "шт", "quantity": "0", "min_quantity": "0", "price": "0"})
        if not data:
            return
        try:
            self.db.add_component(
                part_number=data["part_number"], name=data["name"],
                category_id=cat["id"], manufacturer_id=man["id"],
                supplier_id=supplier_id, description=data["description"],
                unit=data["unit"] or "шт", quantity=int(data["quantity"] or 0),
                min_quantity=int(data["min_quantity"] or 0),
                price=float(data["price"] or 0),
                weight_g=float(data["weight_g"]) if data["weight_g"] else None)
            self.refresh_all()
            messagebox.showinfo("Готово", "Комплектующее добавлено")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def edit_component_dialog(self):
        sel = self.tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        comp = self.db.get_component(cid)
        data = self._dialog_entries("Изменить комплектующее", [
            ("part_number", "Артикул"),
            ("name", "Название"),
            ("description", "Описание"),
            ("unit", "Ед. изм."),
            ("quantity", "Количество"),
            ("min_quantity", "Мин. запас"),
            ("price", "Цена"),
            ("weight_g", "Масса (г)"),
        ], initial=comp)
        if not data:
            return
        try:
            self.db.update_component(
                cid,
                part_number=data["part_number"], name=data["name"],
                description=data["description"], unit=data["unit"] or "шт",
                quantity=int(data["quantity"] or 0),
                min_quantity=int(data["min_quantity"] or 0),
                price=float(data["price"] or 0),
                weight_g=float(data["weight_g"]) if data["weight_g"] else None)
            self.refresh_all()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def delete_component(self):
        sel = self.tree.selection()
        if not sel:
            return
        if not messagebox.askyesno("Удалить", "Удалить выбранное комплектующее?"):
            return
        self.db.delete_component(int(sel[0]))
        self.refresh_all()

    def stock_movement_dialog(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Выбор", "Выберите комплектующее в таблице")
            return
        cid = int(sel[0])
        comp = self.db.get_component(cid)
        op = simpledialog.askstring("Операция",
            f"{comp['name']}\nТекущий остаток: {comp['quantity']}\n\n"
            "Введите операцию: IN (приход), OUT (расход), ADJUST (корректировка)",
            parent=self)
        if not op:
            return
        op = op.strip().upper()
        if op not in ("IN", "OUT", "ADJUST"):
            messagebox.showerror("Ошибка", "Допустимо: IN / OUT / ADJUST")
            return
        qty = simpledialog.askinteger("Количество", "Введите количество:", parent=self, minvalue=0)
        if qty is None:
            return
        comment = simpledialog.askstring("Комментарий", "Комментарий (необязательно):", parent=self)
        try:
            self.db.move_stock(cid, op, qty, comment or "")
            self.refresh_all()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def specs_dialog(self):
        sel = self.tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        comp = self.db.get_component(cid)
        win = tk.Toplevel(self)
        win.title(f"Характеристики: {comp['name']}")
        win.geometry("520x360")
        cols = ("name", "value", "unit")
        tree = ttk.Treeview(win, columns=cols, show="headings")
        for c, h in zip(cols, ("Параметр", "Значение", "Ед.")):
            tree.heading(c, text=h)
            tree.column(c, width=150)
        tree.pack(fill="both", expand=True, padx=6, pady=6)

        def reload():
            for i in tree.get_children():
                tree.delete(i)
            for s in self.db.get_specs(cid):
                tree.insert("", "end", values=(s["spec_name"], s["spec_value"], s["spec_unit"]))

        def add():
            d = self._dialog_entries("Новая характеристика", [
                ("spec_name", "Параметр"),
                ("spec_value", "Значение"),
                ("spec_unit", "Ед. изм.")])
            if d and d["spec_name"]:
                self.db.add_spec(cid, d["spec_name"], d["spec_value"], d["spec_unit"])
                reload()

        reload()
        ttk.Button(win, text="+ Добавить характеристику", command=add).pack(pady=4)

    def show_low_stock(self):
        rows = self.db.low_stock()
        msg = "\n".join(f"• {r['name']}: {r['quantity']} (мин. {r['min_quantity']})"
                        for r in rows) or "Все запасы в норме"
        messagebox.showinfo("Низкий запас", msg)

    # ---------- Действия: справочники ----------
    def add_supplier_dialog(self):
        d = self._dialog_entries("Новый поставщик", [
            ("name", "Название"), ("contact_person", "Контактное лицо"),
            ("phone", "Телефон"), ("email", "Email"), ("address", "Адрес")])
        if d and d["name"]:
            try:
                self.db.add_supplier(**{k: d[k] for k in
                    ("name", "contact_person", "phone", "email", "address")})
                self.refresh_all()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def add_category_dialog(self):
        d = self._dialog_entries("Новая категория",
            [("name", "Название"), ("description", "Описание")])
        if d and d["name"]:
            try:
                self.db.add_category(d["name"], d["description"])
                self.refresh_all()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def add_manufacturer_dialog(self):
        d = self._dialog_entries("Новый производитель",
            [("name", "Название"), ("country", "Страна"), ("website", "Сайт")])
        if d and d["name"]:
            try:
                self.db.add_manufacturer(d["name"], d["country"], d["website"])
                self.refresh_all()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    # ---------- Действия: проекты ----------
    def add_project_dialog(self):
        d = self._dialog_entries("Новый проект",
            [("name", "Название"), ("description", "Описание")])
        if d and d["name"]:
            self.db.add_project(d["name"], d["description"])
            self.refresh_projects()

    def add_to_project_dialog(self):
        if not self._projects:
            return
        sel = self.proj_list.curselection()
        if not sel:
            messagebox.showinfo("Выбор", "Выберите проект")
            return
        proj = self._projects[sel[0]]
        comps = self.db.get_components()
        if not comps:
            return
        comp = self._choose("Выберите комплектующее", comps)
        if not comp:
            return
        qty = simpledialog.askinteger("Количество", "Сколько единиц?", parent=self, minvalue=1, initialvalue=1)
        if not qty:
            return
        self.db.add_component_to_project(proj["id"], comp["id"], qty)
        self._on_project_select()

    def _on_project_select(self, _=None):
        sel = self.proj_list.curselection()
        if not sel:
            return
        proj = self._projects[sel[0]]
        for i in self.bom_tree.get_children():
            self.bom_tree.delete(i)
        total = 0.0
        for r in self.db.get_project_bom(proj["id"]):
            self.bom_tree.insert("", "end", values=(
                r["part_number"], r["name"], r["quantity"],
                f"{r['price']:.2f}", f"{r['total']:.2f}"))
            total += r["total"]
        self.proj_total.config(text=f"Итого: {total:,.2f} ₽")


if __name__ == "__main__":
    # Первичная инициализация БД (если ещё нет)
    from database import create_database
    create_database()
    app = BASApp()
    app.mainloop()