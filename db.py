import os
import re
from pathlib import Path

import pymysql
import pymysql.cursors
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

DB_CONFIG = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', '3306')),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'beauty_retail'),
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
}

def get_db_connection():
    # Make sure to catch exceptions when using this function
    conn = pymysql.connect(**DB_CONFIG)
    return conn

def init_db():
    # First, connect without database to create it if it doesn't exist
    database = DB_CONFIG['database']
    if not re.fullmatch(r'[A-Za-z0-9_]+', database):
        raise ValueError('DB_NAME must contain only letters, digits and underscores')
    setup_config = {key: value for key, value in DB_CONFIG.items() if key != 'database'}
    with pymysql.connect(**setup_config) as conn_setup:
        with conn_setup.cursor() as cursor_setup:
            cursor_setup.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4")
        conn_setup.commit()

    # Now connect to the database
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Read and execute schema
    with Path(__file__).with_name('schema_mysql.sql').open(encoding='utf-8') as f:
        schema_script = f.read()
    
    # pymysql doesn't have executescript, we split by ';'
    statements = schema_script.split(';')
    for statement in statements:
        if statement.strip():
            cursor.execute(statement)
            
    conn.commit()

    # Insert Dummy Data only if empty
    tables = ('brands', 'categories', 'customers', 'products', 'orders', 'order_items', 'reviews')
    empty = True
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) AS count FROM {table}")
        if cursor.fetchone()['count']:
            empty = False
    if empty:
        print("Inserting dummy data...")
        # Brands
        cursor.executemany("INSERT INTO brands (BrandName, CountryOfOrigin) VALUES (%s, %s)", [
            ('Loreal Paris', 'France'),
            ('Maybelline', 'USA'),
            ('MAC Cosmetics', 'Canada'),
            ('NARS', 'France'),
            ('Fenty Beauty', 'USA')
        ])
        
        # Categories
        cursor.executemany("INSERT INTO categories (CategoryName) VALUES (%s)", [
            ('Face Makeup',),
            ('Eye Makeup',),
            ('Lip Makeup',),
            ('Skincare',),
            ('Fragrance',)
        ])
        
        # Customers
        cursor.executemany("INSERT INTO customers (FirstName, LastName, Email) VALUES (%s, %s, %s)", [
            ('Demo', 'Customer A', 'customer.a@example.com'),
            ('Demo', 'Customer B', 'customer.b@example.com'),
            ('Demo', 'Customer C', 'customer.c@example.com'),
            ('Demo', 'Customer D', 'customer.d@example.com')
        ])
        
        cursor.execute('SELECT idbrands FROM brands ORDER BY idbrands')
        brand_ids = [row['idbrands'] for row in cursor.fetchall()]
        cursor.execute('SELECT idcategories FROM categories ORDER BY idcategories')
        category_ids = [row['idcategories'] for row in cursor.fetchall()]
        cursor.execute('SELECT idcustomers FROM customers ORDER BY idcustomers')
        customer_ids = [row['idcustomers'] for row in cursor.fetchall()]
        # Products
        cursor.executemany("INSERT INTO products (ProductName, Price, Stock, idbrands, idcategories) VALUES (%s, %s, %s, %s, %s)", [
            ('True Match Foundation', 65.50, 100, brand_ids[0], category_ids[0]),
            ('Lash Sensational Mascara', 45.00, 150, brand_ids[1], category_ids[1]),
            ('Ruby Woo Lipstick', 110.00, 50, brand_ids[2], category_ids[2]),
            ('Radiant Creamy Concealer', 150.00, 80, brand_ids[3], category_ids[0]),
            ('Gloss Bomb Universal Lip Luminizer', 105.00, 200, brand_ids[4], category_ids[2]),
            ('Pro Filt Soft Matte Foundation', 190.00, 60, brand_ids[4], category_ids[0])
        ])
        
        cursor.execute('SELECT idproducts FROM products ORDER BY idproducts')
        product_ids = [row['idproducts'] for row in cursor.fetchall()]
        # Orders
        cursor.executemany("INSERT INTO orders (idcustomers) VALUES (%s)", [
            (customer_ids[0],), (customer_ids[1],), (customer_ids[2],)
        ])
        
        cursor.execute('SELECT idorders FROM orders ORDER BY idorders')
        order_ids = [row['idorders'] for row in cursor.fetchall()]
        # Order Items
        cursor.executemany("INSERT INTO order_items (idorders, idproducts, Quantity, UnitPrice) VALUES (%s, %s, %s, %s)", [
            (order_ids[0], product_ids[0], 2, 65.50), # Two foundations
            (order_ids[0], product_ids[1], 1, 45.00), # One mascara
            (order_ids[1], product_ids[2], 1, 110.00),# One lipstick
            (order_ids[2], product_ids[4], 3, 105.00) # Three lip glosses
        ])
        
        # Reviews
        cursor.executemany("INSERT INTO reviews (idcustomers, idproducts, idorders, Rating, Comment) VALUES (%s, %s, %s, %s, %s)", [
            (customer_ids[0], product_ids[0], order_ids[0], 5, 'Acoperire excelenta, rezista toata ziua!'),
            (customer_ids[1], product_ids[2], order_ids[1], 4, 'Culoare superba, dar usuca putin buzele.'),
            (customer_ids[2], product_ids[4], order_ids[2], 5, 'Cel mai bun gloss, ofera o stralucire uimitoare.')
        ])
        
        conn.commit()
        print("Database initialized successfully with dummy data.")
    else:
        print("Database already contains data.")
        
    conn.close()

if __name__ == '__main__':
    init_db()
