from flask import Flask, render_template, request, redirect, url_for, flash
import os
import secrets
from decimal import Decimal, InvalidOperation
from db import get_db_connection

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY') or secrets.token_hex(32)

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT r.Rating, r.Comment, p.ProductName, c.FirstName
        FROM reviews r
        JOIN products p ON r.idproducts = p.idproducts
        JOIN customers c ON r.idcustomers = c.idcustomers
        ORDER BY r.idreviews DESC LIMIT 6
    ''')
    recent_reviews = cursor.fetchall()
    
    cursor.execute('SELECT ProductName, Price FROM products WHERE Price > 100')
    premium_products = cursor.fetchall()
    
    conn.close()
    return render_template('index.html', reviews=recent_reviews, premium_products=premium_products)

# --- CRUD for Products ---

@app.route('/products')
def products():
   
    conn = get_db_connection()
    cursor = conn.cursor()
    query = '''
        SELECT p.idproducts, p.ProductName, p.Price, p.Stock, b.BrandName, c.CategoryName
        FROM products p
        LEFT JOIN brands b ON p.idbrands = b.idbrands
        LEFT JOIN categories c ON p.idcategories = c.idcategories
    '''
    cursor.execute(query)
    products_list = cursor.fetchall()
    conn.close()
    return render_template('products.html', products=products_list)

@app.route('/products/add', methods=('GET', 'POST'))
def add_product():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM brands')
    brands = cursor.fetchall()
    
    cursor.execute('SELECT * FROM categories')
    categories = cursor.fetchall()
    
    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        stock = request.form['stock']
        brand_id = request.form['brand_id']
        category_id = request.form['category_id']

        if not name or not price or not stock:
            flash('Name, Price and Stock are required!', 'danger')
        else:
            try:
                if not Decimal(price).is_finite() or Decimal(price) <= 0 or int(stock) < 0:
                    flash('Prețul trebuie să fie pozitiv, iar stocul nu poate fi negativ!', 'danger')
                    return redirect(url_for('add_product'))
                    
                cursor.execute('INSERT INTO products (ProductName, Price, Stock, idbrands, idcategories) VALUES (%s, %s, %s, %s, %s)',
                               (name, price, stock, brand_id, category_id))
                conn.commit()
                flash('Product successfully added!', 'success')
            except (ValueError, InvalidOperation):
                flash('Preț invalid!', 'danger')
            except Exception as e:
                flash(f'An error occurred: {e}', 'danger')
            finally:
                conn.close()
            return redirect(url_for('products'))

    conn.close()
    return render_template('add_product.html', brands=brands, categories=categories)

@app.route('/products/edit/<int:id>', methods=('GET', 'POST'))
def edit_product(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM products WHERE idproducts = %s', (id,))
    product = cursor.fetchone()
    
    cursor.execute('SELECT * FROM brands')
    brands = cursor.fetchall()
    
    cursor.execute('SELECT * FROM categories')
    categories = cursor.fetchall()

    if product is None:
        conn.close()
        flash('Product not found!', 'danger')
        return redirect(url_for('products'))

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        stock = request.form['stock']
        brand_id = request.form['brand_id']
        category_id = request.form['category_id']

        try:
            if not Decimal(price).is_finite() or Decimal(price) <= 0 or int(stock) < 0:
                flash('Prețul trebuie să fie pozitiv, iar stocul nu poate fi negativ!', 'danger')
                return redirect(url_for('edit_product', id=id))
                
            cursor.execute('UPDATE products SET ProductName = %s, Price = %s, Stock = %s, idbrands = %s, idcategories = %s WHERE idproducts = %s',
                           (name, price, stock, brand_id, category_id, id))
            conn.commit()
            flash('Product successfully updated!', 'success')
        except (ValueError, InvalidOperation):
            flash('Preț invalid!', 'danger')
        except Exception as e:
            flash(f'An error occurred during update: {e}', 'danger')
        finally:
            conn.close()
        return redirect(url_for('products'))

    conn.close()
    return render_template('edit_product.html', product=product, brands=brands, categories=categories)

@app.route('/products/delete/<int:id>', methods=('POST',))
def delete_product(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM products WHERE idproducts = %s', (id,))
        conn.commit()
        flash('Product successfully deleted!', 'success')
    except Exception as e:
        flash(f'Nu se poate șterge produsul (posibil să fie într-o comandă sau recenzie): {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('products'))



# --- Dashboard ---
@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT AVG(Price) as AvgPrice FROM products')
    avg_row = cursor.fetchone()
    avg_price = avg_row['AvgPrice'] if avg_row and avg_row['AvgPrice'] else 0
    
    cursor.execute('''
        SELECT ProductName, Price 
        FROM products 
        WHERE Price > (SELECT AVG(Price) FROM products)
        ORDER BY Price DESC
    ''')
    expensive_products = cursor.fetchall()
    
    cursor.execute('SELECT SUM(Price * Stock) as TotalValue FROM products')
    total_val_row = cursor.fetchone()
    total_value = total_val_row['TotalValue'] if total_val_row and total_val_row['TotalValue'] else 0
    
    conn.close()
    
    return render_template('dashboard.html', expensive_products=expensive_products, avg_price=avg_price, total_value=total_value)

# --- CRUD for Categories ---
@app.route('/categories')
def categories():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM categories')
    items = cursor.fetchall()
    conn.close()
    return render_template('categories.html', items=items)

@app.route('/categories/form', methods=('GET', 'POST'))
@app.route('/categories/form/<int:id>', methods=('GET', 'POST'))
def category_form(id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    item = None
    if id:
        cursor.execute('SELECT * FROM categories WHERE idcategories = %s', (id,))
        item = cursor.fetchone()
        
    if request.method == 'POST':
        name = request.form['name']
        try:
            if id:
                cursor.execute('UPDATE categories SET CategoryName = %s WHERE idcategories = %s', (name, id))
                flash('Categorie actualizată!', 'success')
            else:
                cursor.execute('INSERT INTO categories (CategoryName) VALUES (%s)', (name,))
                flash('Categorie adăugată!', 'success')
            conn.commit()
            return redirect(url_for('categories'))
        except Exception as e:
            conn.rollback()
            flash(f'Eroare: {e}', 'danger')
            return redirect(url_for('category_form', id=id) if id else url_for('category_form'))
        finally:
            conn.close()

    conn.close()
    return render_template('category_form.html', item=item)

@app.route('/categories/delete/<int:id>', methods=('POST',))
def delete_category(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM categories WHERE idcategories = %s', (id,))
        conn.commit()
        flash('Categorie ștearsă!', 'success')
    except Exception as e:
        flash(f'Eroare la ștergere: {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('categories'))

# --- CRUD for Brands ---
@app.route('/brands')
def brands():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT idbrands, UPPER(BrandName) as BrandName, CountryOfOrigin FROM brands')
    items = cursor.fetchall()
    conn.close()
    return render_template('brands.html', items=items)

@app.route('/brands/form', methods=('GET', 'POST'))
@app.route('/brands/form/<int:id>', methods=('GET', 'POST'))
def brand_form(id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    item = None
    if id:
        cursor.execute('SELECT * FROM brands WHERE idbrands = %s', (id,))
        item = cursor.fetchone()
        
    if request.method == 'POST':
        name = request.form['name']
        country = request.form['country']
        try:
            if id:
                cursor.execute('UPDATE brands SET BrandName = %s, CountryOfOrigin = %s WHERE idbrands = %s', (name, country, id))
                flash('Brand actualizat!', 'success')
            else:
                cursor.execute('INSERT INTO brands (BrandName, CountryOfOrigin) VALUES (%s, %s)', (name, country))
                flash('Brand adăugat!', 'success')
            conn.commit()
            return redirect(url_for('brands'))
        except Exception as e:
            conn.rollback()
            flash(f'Eroare: {e}', 'danger')
            return redirect(url_for('brand_form', id=id) if id else url_for('brand_form'))
        finally:
            conn.close()

    conn.close()
    return render_template('brand_form.html', item=item)

@app.route('/brands/delete/<int:id>', methods=('POST',))
def delete_brand(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM brands WHERE idbrands = %s', (id,))
        conn.commit()
        flash('Brand șters!', 'success')
    except Exception as e:
        flash(f'Eroare la ștergere: {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('brands'))

# --- CRUD for Customers ---
@app.route('/customers')
def customers():
    sort_order = request.args.get('sort', '')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if sort_order == 'asc':
        cursor.execute('SELECT * FROM customers ORDER BY LastName ASC')
    elif sort_order == 'desc':
        cursor.execute('SELECT * FROM customers ORDER BY LastName DESC')
    else:
        cursor.execute('SELECT * FROM customers')
        
    items = cursor.fetchall()
    conn.close()
    return render_template('customers.html', items=items, current_sort=sort_order)

@app.route('/customers/form', methods=('GET', 'POST'))
@app.route('/customers/form/<int:id>', methods=('GET', 'POST'))
def customer_form(id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    item = None
    if id:
        cursor.execute('SELECT * FROM customers WHERE idcustomers = %s', (id,))
        item = cursor.fetchone()
        
    if request.method == 'POST':
        first = request.form['first_name']
        last = request.form['last_name']
        email = request.form['email']
        try:
            if id:
                cursor.execute('UPDATE customers SET FirstName = %s, LastName = %s, Email = %s WHERE idcustomers = %s', (first, last, email, id))
                flash('Client actualizat!', 'success')
            else:
                cursor.execute('INSERT INTO customers (FirstName, LastName, Email) VALUES (%s, %s, %s)', (first, last, email))
                flash('Client adăugat!', 'success')
            conn.commit()
            return redirect(url_for('customers'))
        except Exception as e:
            conn.rollback()
            flash(f'Eroare: {e}', 'danger')
            return redirect(url_for('customer_form', id=id) if id else url_for('customer_form'))
        finally:
            conn.close()

    conn.close()
    return render_template('customer_form.html', item=item)

@app.route('/customers/delete/<int:id>', methods=('POST',))
def delete_customer(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM customers WHERE idcustomers = %s', (id,))
        conn.commit()
        flash('Client șters!', 'success')
    except Exception as e:
        flash(f'Eroare la ștergere: {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('customers'))

# --- CRUD for Orders ---
@app.route('/orders')
def orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.idorders, o.OrderDate, c.FirstName, c.LastName 
        FROM orders o 
        JOIN customers c ON o.idcustomers = c.idcustomers
    ''')
    items = cursor.fetchall()
    conn.close()
    return render_template('orders.html', items=items)

@app.route('/orders/form', methods=('GET', 'POST'))
@app.route('/orders/form/<int:id>', methods=('GET', 'POST'))
def order_form(id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    item = None
    if id:
        cursor.execute('SELECT * FROM orders WHERE idorders = %s', (id,))
        item = cursor.fetchone()
        
    cursor.execute('SELECT * FROM customers')
    customers_list = cursor.fetchall()
        
    if request.method == 'POST':
        customer_id = request.form['customer_id']
        try:
            if id:
                cursor.execute('SELECT idreviews FROM reviews WHERE idorders = %s AND idcustomers <> %s', (id, customer_id))
                if cursor.fetchone():
                    flash('Clientul nu poate fi schimbat cât timp comanda are recenzii.', 'warning')
                    return redirect(url_for('orders'))
                cursor.execute('UPDATE orders SET idcustomers = %s WHERE idorders = %s', (customer_id, id))
                flash('Comandă actualizată!', 'success')
            else:
                cursor.execute('INSERT INTO orders (idcustomers) VALUES (%s)', (customer_id,))
                flash('Comandă creată!', 'success')
            conn.commit()
            return redirect(url_for('orders'))
        except Exception as e:
            conn.rollback()
            flash(f'Eroare: {e}', 'danger')
            return redirect(url_for('order_form', id=id) if id else url_for('order_form'))
        finally:
            conn.close()

    conn.close()
    return render_template('order_form.html', item=item, customers=customers_list)

@app.route('/orders/delete/<int:id>', methods=('POST',))
def delete_order(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT idproducts, Quantity FROM order_items WHERE idorders = %s FOR UPDATE', (id,))
        for order_item in cursor.fetchall():
            cursor.execute('UPDATE products SET Stock = Stock + %s WHERE idproducts = %s',
                           (order_item['Quantity'], order_item['idproducts']))
        cursor.execute('DELETE FROM reviews WHERE idorders = %s', (id,))
        cursor.execute('DELETE FROM order_items WHERE idorders = %s', (id,))
        cursor.execute('DELETE FROM orders WHERE idorders = %s', (id,))
        conn.commit()
        flash('Comandă ștearsă (inclusiv produsele și recenziile asociate)!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Eroare la ștergere: {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('orders'))

# --- CRUD for Order Items ---
@app.route('/order_items')
def order_items():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            oi.idorders, 
            c.FirstName, c.LastName,
            oi.idproducts, p.ProductName, 
            oi.Quantity, oi.UnitPrice,
            (oi.Quantity * oi.UnitPrice) AS Subtotal
        FROM order_items oi
        JOIN orders o ON oi.idorders = o.idorders
        JOIN customers c ON o.idcustomers = c.idcustomers
        JOIN products p ON oi.idproducts = p.idproducts
        ORDER BY oi.idorders DESC
    ''')
    items = cursor.fetchall()
    conn.close()
    return render_template('order_items.html', items=items)

@app.route('/order_items/form', methods=('GET', 'POST'))
def order_item_form():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT o.idorders, c.FirstName, c.LastName 
        FROM orders o JOIN customers c ON o.idcustomers = c.idcustomers
    ''')
    orders_list = cursor.fetchall()
    
    cursor.execute('SELECT idproducts, ProductName, Price FROM products')
    products_list = cursor.fetchall()
        
    if request.method == 'POST':
        o_id = request.form['idorders']
        p_id = request.form['idproducts']
        try:
            qty = int(request.form['quantity'])
            if qty <= 0:
                raise ValueError
        except ValueError:
            flash('Cantitatea trebuie să fie un număr întreg pozitiv!', 'danger')
            conn.close()
            return redirect(url_for('order_item_form'))

        try:
            cursor.execute('SELECT Price, Stock FROM products WHERE idproducts = %s FOR UPDATE', (p_id,))
            product_data = cursor.fetchone()
            
            if not product_data:
                flash('Produsul nu există!', 'danger')
                return redirect(url_for('order_items'))

            current_price = product_data['Price']
            current_stock = product_data['Stock']

            if qty > current_stock:
                flash(f'Stoc insuficient! Mai sunt doar {current_stock} bucăți.', 'warning')
                return redirect(url_for('order_item_form'))
                
            cursor.execute('''
                INSERT INTO order_items (idorders, idproducts, Quantity, UnitPrice) 
                VALUES (%s, %s, %s, %s)
            ''', (o_id, p_id, qty, current_price))
            
            cursor.execute('UPDATE products SET Stock = Stock - %s WHERE idproducts = %s', (qty, p_id))
            flash('Produs adăugat în comandă! Prețul a fost preluat automat, iar stocul a scăzut.', 'success')
                
            conn.commit() 
            return redirect(url_for('order_items'))
            
        except Exception as e:
            conn.rollback() 
            flash(f'Eroare: {e}', 'danger')
        finally:
            conn.close()
        return redirect(url_for('order_item_form'))

    conn.close()
    return render_template('order_item_form.html', orders=orders_list, products=products_list)

@app.route('/order_items/delete/<int:order_id>/<int:product_id>', methods=('POST',))
def delete_order_item(order_id, product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT idreviews FROM reviews WHERE idorders = %s AND idproducts = %s', (order_id, product_id))
        if cursor.fetchone():
            flash('Șterge mai întâi recenziile asociate produsului din această comandă.', 'warning')
            return redirect(url_for('order_items'))
        # Prealuam cantitatea care fusese comandata pentru a o adauga inapoi in stoc
        cursor.execute('SELECT Quantity FROM order_items WHERE idorders = %s AND idproducts = %s FOR UPDATE', (order_id, product_id))
        order_item = cursor.fetchone()
        
        if order_item:
            qty_to_return = order_item['Quantity']
            cursor.execute('UPDATE products SET Stock = Stock + %s WHERE idproducts = %s', (qty_to_return, product_id))
        
        cursor.execute('DELETE FROM order_items WHERE idorders = %s AND idproducts = %s', (order_id, product_id))
        conn.commit()
        flash('Produs șters din comandă, iar stocul a fost returnat!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Eroare la ștergere: {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('order_items'))

# --- CRUD for Reviews ---
@app.route('/reviews')
def reviews():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT r.idreviews, r.Rating, r.Comment, r.ReviewDate, r.idorders, p.ProductName, c.FirstName, c.LastName
        FROM reviews r
        JOIN products p ON r.idproducts = p.idproducts
        JOIN customers c ON r.idcustomers = c.idcustomers
        ORDER BY r.idreviews DESC
    ''')
    items = cursor.fetchall()
    
    cursor.execute('SELECT Rating, COUNT(*) as Count FROM reviews GROUP BY Rating ORDER BY Rating DESC')
    stats = cursor.fetchall()
    
    conn.close()
    return render_template('reviews.html', items=items, stats=stats)

@app.route('/reviews/form', methods=('GET', 'POST'))
@app.route('/reviews/form/<int:id>', methods=('GET', 'POST'))
def review_form(id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    item = None
    if id:
        cursor.execute('SELECT * FROM reviews WHERE idreviews = %s', (id,))
        item = cursor.fetchone()
        
    cursor.execute('SELECT idcustomers, FirstName, LastName FROM customers')
    customers_list = cursor.fetchall()
    
    cursor.execute('SELECT idproducts, ProductName FROM products')
    products_list = cursor.fetchall()
    
    cursor.execute('SELECT idorders FROM orders')
    orders_list = cursor.fetchall()
        
    if request.method == 'POST':
        c_id = request.form['idcustomers']
        p_id = request.form['idproducts']
        o_id = request.form['idorders']
        rating = request.form['rating']
        comment = request.form['comment']
        # Validare logica: Clientul a plasat acea comanda, si comanda contine acel produs?
        cursor.execute('''
            SELECT o.idorders 
            FROM orders o
            JOIN order_items oi ON o.idorders = oi.idorders
            WHERE o.idcustomers = %s AND o.idorders = %s AND oi.idproducts = %s
        ''', (c_id, o_id, p_id))
        
        if not cursor.fetchone():
            flash('Eroare: Clientul selectat nu a achiziționat acest produs în comanda specificată!', 'danger')
            conn.close()
            return redirect(url_for('review_form', id=id) if id else url_for('review_form'))

        try:
            if id:
                cursor.execute('UPDATE reviews SET idcustomers=%s, idproducts=%s, idorders=%s, Rating=%s, Comment=%s WHERE idreviews=%s', 
                               (c_id, p_id, o_id, rating, comment, id))
                flash('Recenzie actualizată!', 'success')
            else:
                cursor.execute('INSERT INTO reviews (idcustomers, idproducts, idorders, Rating, Comment) VALUES (%s, %s, %s, %s, %s)', 
                               (c_id, p_id, o_id, rating, comment))
                flash('Recenzie adăugată!', 'success')
            conn.commit()
            return redirect(url_for('reviews'))
        except Exception as e:
            conn.rollback()
            flash(f'Eroare: {e}', 'danger')
            return redirect(url_for('review_form', id=id) if id else url_for('review_form'))
        finally:
            conn.close()

    conn.close()
    return render_template('review_form.html', item=item, customers=customers_list, products=products_list, orders=orders_list)

@app.route('/reviews/delete/<int:id>', methods=('POST',))
def delete_review(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM reviews WHERE idreviews = %s', (id,))
        conn.commit()
        flash('Recenzie ștearsă!', 'success')
    except Exception as e:
        flash(f'Eroare la ștergere: {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('reviews'))

if __name__ == '__main__':
    app.run(host='127.0.0.1', debug=False)
