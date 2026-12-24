"""Exercise the real source statement builder against inert SQLite rows."""

import ast
import asyncio
import sqlite3
from pathlib import Path
from types import SimpleNamespace


def test_product_catalog_page_has_stable_tie_order_and_keeps_filters():
    path = Path(__file__).resolve().parents[1] / "app/services/product.py"
    fn = next(node for node in ast.parse(path.read_text()).body if getattr(node, "name", None) == "list_products")

    class Column:
        def __init__(self, name):
            self.name = name

        def __eq__(self, value):
            return self.name, value

        def desc(self):
            return self.name + " DESC"

    product = SimpleNamespace(**{
        n: Column(n) for n in ("id", "created_at", "is_active", "purchase_type")
    })

    class Select:
        def __init__(self, target):
            self.target = "id" if target is product else target
            self.filters, self.order = [], ()
            self.start, self.size = 0, -1

        def where(self, pair):
            self.filters.append(pair)
            return self

        def order_by(self, *order):
            self.order = order
            return self

        def offset(self, start):
            self.start = start
            return self

        def limit(self, size):
            self.size = size
            return self

    scope = dict(select=Select, Product=product, AsyncSession=object,
                 func=SimpleNamespace(count=lambda _: "COUNT(*)"))
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), "exec"), scope)
    with sqlite3.connect(":memory:") as connection:
        connection.execute("CREATE TABLE catalog(id, created_at, is_active, purchase_type)")
        connection.executemany("INSERT INTO catalog VALUES(?,?,?,?)", [
            (101, 2, True, "inert"), (102, 2, True, "inert"),
            (103, 3, True, "other"), (105, 3, False, "inert"),
        ])

        class SyntheticDB:
            def __init__(self):
                self.statements = []

            async def execute(self, q):
                sql = "SELECT " + q.target + " FROM catalog"
                if q.filters:
                    sql += " WHERE " + " AND ".join(k + " = ?" for k, _ in q.filters)
                if q.order:
                    sql += " ORDER BY " + ", ".join(q.order)
                rows = connection.execute(
                    sql + " LIMIT ? OFFSET ?", [v for _, v in q.filters] + [q.size, q.start]
                ).fetchall()
                self.statements.append((sql, q.order, q.start, q.size))
                return SimpleNamespace(
                    scalar=lambda: rows[0][0],
                    scalars=lambda: SimpleNamespace(all=lambda: [row[0] for row in rows]),
                )

        db = SyntheticDB()
        first = asyncio.run(scope["list_products"](db, is_active=True, purchase_type="inert", page=1, per_page=1))
        second = asyncio.run(scope["list_products"](db, is_active=True, purchase_type="inert", page=2, per_page=1))
        assert first["items"] == [102] and second["items"] == [101]
        assert first["total"] == second["total"] == 2
        assert db.statements[-1][1:] == (("created_at DESC", "id DESC"), 1, 1)
