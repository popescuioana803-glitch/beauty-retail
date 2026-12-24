"""Integration-style Flask tests against a temporary SQL database.

SQLite is used only as a local test double for the MySQL connection.
For a real MySQL run, set BEAUTY_TEST_MYSQL=1 and DB_NAME=beauty_retail_test
on a disposable server; the test database must not already contain tables.
"""
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app as web
import db


class SQLiteCursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, sql, args=()):
        if sql.lstrip().startswith("CREATE DATABASE"):
            return
        sql = sql.replace(" FOR UPDATE", "").replace("%s", "?")
        sql = re.sub(r"INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY",
                     "INTEGER PRIMARY KEY AUTOINCREMENT", sql)
        self.cursor.execute(sql, args)

    def executemany(self, sql, args):
        self.cursor.executemany(sql.replace("%s", "?"), args)

    def fetchone(self):
        row = self.cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in self.cursor.fetchall()]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cursor.close()


class SQLiteConnection:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.closed = False

    def cursor(self):
        return SQLiteCursor(self.conn.cursor())

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        if self.closed:
            raise RuntimeError('Connection already closed')
        self.conn.close()
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class BeautyRetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real_mysql = os.getenv("BEAUTY_TEST_MYSQL") == "1"
        if cls.real_mysql:
            if db.DB_CONFIG["database"] != "beauty_retail_test":
                raise RuntimeError("Use a dedicated database named beauty_retail_test")
            config = {k: v for k, v in db.DB_CONFIG.items() if k != "database"}
            with db.pymysql.connect(**config) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SHOW DATABASES LIKE %s", ("beauty_retail_test",))
                    if cursor.fetchone():
                        raise RuntimeError("The disposable test database must not already exist")
        else:
            cls.temp = tempfile.TemporaryDirectory()
            cls.path = Path(cls.temp.name) / "test.sqlite"
            cls.mock = patch.object(db.pymysql, "connect",
                                   side_effect=lambda **_: SQLiteConnection(cls.path))
            cls.mock.start()
        db.init_db()
        db.init_db()
        web.app.config.update(TESTING=True)
        cls.client = web.app.test_client()

    @classmethod
    def tearDownClass(cls):
        if cls.real_mysql:
            # Only the newly created disposable database can be removed.
            config = {k: v for k, v in db.DB_CONFIG.items() if k != "database"}
            with db.pymysql.connect(**config) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DROP DATABASE beauty_retail_test")
                conn.commit()
        else:
            cls.mock.stop()
            cls.temp.cleanup()

    def query(self, sql, args=()):
        conn = db.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, args)
            return cursor.fetchall()
        finally:
            conn.close()

    def submit(self, url, data=None):
        response = self.client.post(url, data=data or {}, follow_redirects=True)
        self.assertEqual(response.status_code, 200, url)
        return response.get_data(as_text=True)

    def test_01_pages_and_seed(self):
        for url in ("/", "/dashboard", "/products", "/products/add",
                    "/products/edit/1", "/brands", "/brands/form", "/brands/form/1",
                    "/categories", "/categories/form", "/categories/form/1",
                    "/customers", "/customers?sort=asc", "/customers?sort=desc",
                    "/customers/form", "/customers/form/1",
                    "/orders", "/orders/form", "/orders/form/1",
                    "/order_items", "/order_items/form",
                    "/reviews", "/reviews/form", "/reviews/form/1",
                    "/static/css/style.css"):
            with self.subTest(url=url):
                with self.client.get(url) as response:
                    self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.query("SELECT * FROM products")), 6)
        self.assertEqual(len(self.query("SELECT * FROM reviews")), 3)

    def test_02_product_crud(self):
        data = {"name": "Test Product", "price": "25.50", "stock": "12",
                "brand_id": "1", "category_id": "1"}
        self.submit("/products/add", data)
        row = self.query("SELECT * FROM products WHERE ProductName=%s", ("Test Product",))[0]
        product_id = row["idproducts"]
        self.assertEqual(row["Stock"], 12)
        self.submit(f"/products/edit/{product_id}", {**data, "stock": "15"})
        self.assertEqual(self.query("SELECT Stock FROM products WHERE idproducts=%s", (product_id,))[0]["Stock"], 15)
        self.submit("/products/add", {**data, "name": "Invalid Product", "stock": "-1"})
        self.assertFalse(self.query("SELECT * FROM products WHERE ProductName=%s", ("Invalid Product",)))
        self.submit(f"/products/delete/{product_id}")
        self.assertFalse(self.query("SELECT * FROM products WHERE idproducts=%s", (product_id,)))

    def test_03_order_stock_and_reviews(self):
        self.submit("/orders/form", {"customer_id": "1"})
        order = self.query("SELECT MAX(idorders) AS id FROM orders")[0]["id"]
        stock = self.query("SELECT Stock FROM products WHERE idproducts=2")[0]["Stock"]
        data = {"idorders": str(order), "idproducts": "2", "quantity": "3"}
        for qty in ("bad", "-2", "0", str(stock + 1)):
            self.submit("/order_items/form", {**data, "quantity": qty})
            self.assertFalse(self.query("SELECT * FROM order_items WHERE idorders=%s", (order,)))
        self.submit("/order_items/form", data)
        self.assertEqual(self.query("SELECT Stock FROM products WHERE idproducts=2")[0]["Stock"], stock-3)
        line = self.query("SELECT * FROM order_items WHERE idorders=%s", (order,))[0]
        self.assertEqual(float(line["UnitPrice"]), 45)
        review = {"idcustomers": "2", "idproducts": "2", "idorders": str(order),
                  "rating": "5", "comment": "Test review"}
        self.submit("/reviews/form", review)
        self.assertFalse(self.query("SELECT * FROM reviews WHERE idorders=%s", (order,)))
        self.submit("/reviews/form", {**review, "idcustomers": "1"})
        review_id = self.query("SELECT idreviews FROM reviews WHERE idorders=%s", (order,))[0]["idreviews"]
        self.submit(f"/order_items/delete/{order}/2")
        self.assertTrue(self.query("SELECT * FROM order_items WHERE idorders=%s", (order,)))
        self.submit(f"/orders/form/{order}", {"customer_id": "2"})
        self.assertEqual(self.query("SELECT idcustomers FROM orders WHERE idorders=%s", (order,))[0]["idcustomers"], 1)
        self.submit(f"/reviews/delete/{review_id}")
        self.submit(f"/order_items/delete/{order}/2")
        self.assertEqual(self.query("SELECT Stock FROM products WHERE idproducts=2")[0]["Stock"], stock)
        self.submit("/order_items/form", data)
        self.submit(f"/orders/delete/{order}")
        self.assertEqual(self.query("SELECT Stock FROM products WHERE idproducts=2")[0]["Stock"], stock)
        self.assertFalse(self.query("SELECT * FROM orders WHERE idorders=%s", (order,)))

    def test_04_lookup_crud(self):
        for url, table, column, key, data, updated in (
            ("brands", "brands", "BrandName", "idbrands",
             {"name":"Test brand", "country":"RO"}, {"name":"Edited brand", "country":"RO"}),
            ("categories", "categories", "CategoryName", "idcategories",
             {"name":"Test category"}, {"name":"Edited category"}),
            ("customers", "customers", "Email", "idcustomers",
             {"first_name":"Demo", "last_name":"Test", "email":"test@example.com"},
             {"first_name":"Demo", "last_name":"Updated", "email":"edited@example.com"}),
        ):
            self.submit(f"/{url}/form", data)
            if table in ('brands', 'categories', 'customers'):
                self.submit(f"/{url}/form", data)  # duplicate unique field
            value = data.get("email", data.get("name"))
            row = self.query(f"SELECT * FROM {table} WHERE {column}=%s", (value,))[0]
            record_id = row[key]
            self.submit(f"/{url}/form/{record_id}", updated)
            self.assertTrue(self.query(f"SELECT * FROM {table} WHERE {column}=%s", (updated.get("email", updated.get("name")),)))
            self.submit(f"/{url}/delete/{record_id}")
            self.assertFalse(self.query(f"SELECT * FROM {table} WHERE {key}=%s", (record_id,)))


if __name__ == "__main__":
    unittest.main()
