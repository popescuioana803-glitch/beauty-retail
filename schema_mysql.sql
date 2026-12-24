-- =========================================================
-- CREARE BAZĂ DE DATE: MAGAZIN DE BEAUTY
-- =========================================================

-- Run python db.py to create the configured database and load this schema.

-- 1. Tabela categories (Categorii produse)
CREATE TABLE IF NOT EXISTS categories (
    idcategories INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    CategoryName VARCHAR(100) NOT NULL UNIQUE 
);

-- 2. Tabela brands (Branduri produse)
CREATE TABLE IF NOT EXISTS brands (
    idbrands INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    BrandName VARCHAR(100) NOT NULL UNIQUE,
    CountryOfOrigin VARCHAR(50) NOT NULL
);

-- 3. Tabela customers (Clienții magazinului)
CREATE TABLE IF NOT EXISTS customers (
    idcustomers INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    FirstName VARCHAR(50) NOT NULL,
    LastName VARCHAR(50) NOT NULL,
    Email VARCHAR(100) NOT NULL UNIQUE,
    RegistrationDate DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Tabela products (Produsele de beauty)
CREATE TABLE IF NOT EXISTS products (
    idproducts INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    ProductName VARCHAR(150) NOT NULL,
    Price DECIMAL(10,2) NOT NULL CHECK (Price >= 0),
    Stock INT NOT NULL CHECK (Stock >= 0),
    idbrands INT UNSIGNED NOT NULL,
    idcategories INT UNSIGNED NOT NULL,
    FOREIGN KEY (idbrands) REFERENCES brands(idbrands),
    FOREIGN KEY (idcategories) REFERENCES categories(idcategories)
);

-- 5. Tabela orders (Comenzile plasate de clienți)
CREATE TABLE IF NOT EXISTS orders (
    idorders INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    OrderDate DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    idcustomers INT UNSIGNED NOT NULL,
    FOREIGN KEY (idcustomers) REFERENCES customers(idcustomers)
);

-- 6. Tabela order_items (Produsele din interiorul fiecărei comenzi)
CREATE TABLE IF NOT EXISTS order_items (
    idorders INT UNSIGNED NOT NULL,
    idproducts INT UNSIGNED NOT NULL,
    Quantity INT NOT NULL CHECK (Quantity > 0),
    UnitPrice DECIMAL(10,2) NOT NULL CHECK (UnitPrice >= 0),
    PRIMARY KEY (idorders, idproducts),
    FOREIGN KEY (idorders) REFERENCES orders(idorders),
    FOREIGN KEY (idproducts) REFERENCES products(idproducts)
);

-- 7. Tabela reviews (Recenziile lăsate de clienți)
CREATE TABLE IF NOT EXISTS reviews (
    idreviews INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    idcustomers INT UNSIGNED NOT NULL,
    idproducts INT UNSIGNED NOT NULL,
    idorders INT UNSIGNED NOT NULL,
    Rating INT NOT NULL CHECK (Rating >= 1 AND Rating <= 5),
    Comment VARCHAR(500), 
    ReviewDate DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (idcustomers) REFERENCES customers(idcustomers),
    FOREIGN KEY (idproducts) REFERENCES products(idproducts),
    FOREIGN KEY (idorders) REFERENCES orders(idorders)
);
