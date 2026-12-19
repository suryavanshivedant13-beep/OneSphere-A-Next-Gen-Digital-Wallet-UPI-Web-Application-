-- ==========================================
-- ONESPHERE DATABASE SCHEMA
-- Database: onesphere_db
-- PostgreSQL
-- ==========================================

-- 1. USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    mobile VARCHAR(15) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    mpin VARCHAR(255),
    wallet_balance DECIMAL(12,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 2. MERCHANTS TABLE
CREATE TABLE IF NOT EXISTS merchants (
    id SERIAL PRIMARY KEY,
    merchant_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    mobile VARCHAR(15),
    password VARCHAR(255) NOT NULL,
    wallet_balance DECIMAL(12,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 3. TRANSACTIONS TABLE
CREATE TABLE IF NOT EXISTS transactions2 (
    id SERIAL PRIMARY KEY,
    sender_id INT REFERENCES users(id),
    receiver_id INT REFERENCES users(id),
    merchant_id INT REFERENCES merchants(id),
    amount DECIMAL(12,2) NOT NULL,
    transaction_type VARCHAR(50),
    description TEXT,
    transaction_status VARCHAR(30) DEFAULT 'SUCCESS',
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 4. QR PAYMENTS TABLE
CREATE TABLE IF NOT EXISTS qr_payments (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    merchant_id INT REFERENCES merchants(id),
    qr_code TEXT,
    amount DECIMAL(12,2),
    payment_status VARCHAR(30) DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 5. MOBILE RECHARGE TABLE
CREATE TABLE IF NOT EXISTS mobile_recharges (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    mobile_number VARCHAR(15) NOT NULL,
    operator VARCHAR(50),
    plan_amount DECIMAL(10,2) NOT NULL,
    plan_details TEXT,
    recharge_status VARCHAR(30) DEFAULT 'PENDING',
    recharge_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 6. FOOD ORDERS TABLE
CREATE TABLE IF NOT EXISTS food_orders (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    restaurant_name VARCHAR(100),
    total_amount DECIMAL(12,2) NOT NULL,
    order_status VARCHAR(30) DEFAULT 'PENDING',
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 7. FOOD ORDER ITEMS TABLE
CREATE TABLE IF NOT EXISTS food_order_items (
    id SERIAL PRIMARY KEY,
    order_id INT REFERENCES food_orders(id) ON DELETE CASCADE,
    food_name VARCHAR(100) NOT NULL,
    quantity INT DEFAULT 1,
    price DECIMAL(10,2) NOT NULL
);


-- 8. TICKET BOOKINGS TABLE
CREATE TABLE IF NOT EXISTS ticket_bookings (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    booking_type VARCHAR(50),
    event_name VARCHAR(150),
    ticket_quantity INT DEFAULT 1,
    total_amount DECIMAL(12,2),
    booking_status VARCHAR(30) DEFAULT 'PENDING',
    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 9. PAYMENT HISTORY TABLE
CREATE TABLE IF NOT EXISTS payment_history (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    transaction_id INT REFERENCES transactions2(id),
    payment_method VARCHAR(50),
    amount DECIMAL(12,2),
    payment_status VARCHAR(30),
    payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================
-- INDEXES
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_users_email
ON users(email);

CREATE INDEX IF NOT EXISTS idx_transactions_sender
ON transactions2(sender_id);

CREATE INDEX IF NOT EXISTS idx_transactions_receiver
ON transactions2(receiver_id);

CREATE INDEX IF NOT EXISTS idx_recharges_user
ON mobile_recharges(user_id);

CREATE INDEX IF NOT EXISTS idx_food_orders_user
ON food_orders(user_id);

CREATE INDEX IF NOT EXISTS idx_bookings_user
ON ticket_bookings(user_id);


-- ==========================================
-- END OF ONESPHERE DATABASE SCHEMA
-- ==========================================
