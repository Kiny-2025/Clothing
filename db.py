from datetime import date
import hashlib
import os
import secrets
import mysql.connector
from mysql.connector import Error


class TrackerError(Exception):
    """User-friendly validation or database error."""


def _get_db_name():
    return os.getenv("MYSQL_DATABASE", "clothing_tracker_db").strip() or "clothing_tracker_db"


def get_connection(use_db=True):
    try:
        kwargs = {
            "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
            "port": int(os.getenv("MYSQL_PORT", "3306")),
            "user": os.getenv("MYSQL_USER", "root"),
            "password": os.getenv("MYSQL_PASSWORD", ""),
            "connection_timeout": 5,
        }
        if use_db:
            kwargs["database"] = _get_db_name()
        conn = mysql.connector.connect(**kwargs)
        if conn.is_connected():
            return conn
    except Error as err:
        raise TrackerError(f"MySQL connection failed: {err}") from err
    raise TrackerError("Could not connect to MySQL.")


def _parse_iso_date(value, label):
    clean = (value or "").strip()
    if not clean:
        raise TrackerError(f"{label} is required (YYYY-MM-DD).")
    if len(clean) != 10:
        raise TrackerError(f"{label} must use YYYY-MM-DD format (e.g., 2026-12-03).")
    try:
        return date.fromisoformat(clean)
    except ValueError as err:
        raise TrackerError(f"{label} is not a valid calendar date (YYYY-MM-DD).") from err


def _parse_positive_int(value, label, allow_zero=False):
    try:
        num = int(str(value).strip())
    except (TypeError, ValueError) as err:
        raise TrackerError(f"{label} must be a whole number.") from err
    min_val = 0 if allow_zero else 1
    if num < min_val:
        raise TrackerError(f"{label} must be at least {min_val}.")
    return num


def _parse_price(value, label="Unit price"):
    raw = str(value or "").strip().replace("$", "").replace(",", "")
    try:
        amount = round(float(raw), 2)
    except ValueError as err:
        raise TrackerError(f"{label} must be a valid number (e.g., 39.99).") from err
    if amount < 0:
        raise TrackerError(f"{label} cannot be negative.")
    return amount


def _hash_password(password, salt_hex=None):
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def _verify_password(password, stored_hash):
    if not stored_hash or "$" not in stored_hash:
        return False
    salt_hex, expected_hex = stored_hash.split("$", 1)
    computed = _hash_password(password, salt_hex).split("$", 1)[1]
    return secrets.compare_digest(computed, expected_hex)


def init_db():
    safe_db = _get_db_name().replace("`", "``")
    root_conn = get_connection(use_db=False)
    root_cur = root_conn.cursor(buffered=True)
    try:
        root_cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{safe_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        root_conn.commit()
    except Error as err:
        raise TrackerError(f"Could not create database: {err.msg}") from err
    finally:
        root_cur.close()
        root_conn.close()

    conn = get_connection(use_db=True)
    cur = conn.cursor(buffered=True)
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(80) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                code_no VARCHAR(40) NOT NULL,
                full_name VARCHAR(120) NOT NULL,
                customer_tier VARCHAR(80) DEFAULT 'Regular',
                contact VARCHAR(80) DEFAULT '',
                email VARCHAR(120) DEFAULT '',
                UNIQUE KEY uq_user_customer_code (user_id, code_no),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS garments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                item_code VARCHAR(40) NOT NULL,
                name VARCHAR(150) NOT NULL,
                category VARCHAR(60) NOT NULL DEFAULT 'Tops',
                size VARCHAR(20) NOT NULL DEFAULT 'M',
                color VARCHAR(50) NOT NULL DEFAULT 'Black',
                unit_price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                stock_qty INT NOT NULL DEFAULT 0,
                reorder_level INT NOT NULL DEFAULT 3,
                UNIQUE KEY uq_user_garment_code (user_id, item_code),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sales_orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                garment_id INT NOT NULL,
                customer_id INT NOT NULL,
                qty INT NOT NULL DEFAULT 1,
                unit_price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                total_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                order_date DATE NOT NULL,
                status ENUM('COMPLETED', 'RESERVED', 'RETURNED') NOT NULL DEFAULT 'COMPLETED',
                notes VARCHAR(255) DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (garment_id) REFERENCES garments(id) ON DELETE RESTRICT,
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT
            )
        """)
        conn.commit()
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database initialization failed: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def seed_sample_data():
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] > 0:
            return

        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
            ("stylist", _hash_password("Thread123!")),
        )
        uid = cur.lastrowid

        cur.executemany(
            """
            INSERT INTO customers (user_id, code_no, full_name, customer_tier, contact, email)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            [
                (uid, "CUST-01", "Camille Santos", "VIP Member", "0917-501-1101", "camille.s@email.com"),
                (uid, "CUST-02", "Daniel Mendoza", "Regular", "0917-501-1102", "dmendoza@email.com"),
                (uid, "CUST-03", "Patricia Lim", "Boutique Reseller", "0917-501-1103", "patricia.lim@email.com"),
            ],
        )
        cur.execute("SELECT id FROM customers WHERE user_id = %s ORDER BY id", (uid,))
        c_ids = [r[0] for r in cur.fetchall()]

        cur.executemany(
            """
            INSERT INTO garments (user_id, item_code, name, category, size, color, unit_price, stock_qty, reorder_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (uid, "TOP-101", "Classic Linen Button-Down", "Tops", "M", "Ivory", 42.00, 12, 4),
                (uid, "BTM-201", "Tailored Pleated Trousers", "Bottoms", "32", "Espresso", 58.00, 2, 4),
                (uid, "OUT-301", "Cropped Raw Denim Jacket", "Outerwear", "L", "Indigo", 76.00, 7, 3),
                (uid, "DRS-401", "Wrap Midi Sundress", "Dresses", "S", "Terracotta", 64.00, 0, 3),
                (uid, "ACC-501", "Braided Saddle Leather Belt", "Accessories", "Free Size", "Cognac", 28.00, 15, 5),
            ],
        )
        cur.execute("SELECT id FROM garments WHERE user_id = %s ORDER BY id", (uid,))
        g_ids = [r[0] for r in cur.fetchall()]

        if len(g_ids) >= 3 and len(c_ids) >= 2:
            cur.execute(
                """
                INSERT INTO sales_orders (user_id, garment_id, customer_id, qty, unit_price, total_amount, order_date, status, notes)
                VALUES (%s, %s, %s, %s, %s, %s, CURDATE() - INTERVAL 3 DAY, 'COMPLETED', 'In-store walk-in purchase')
                """,
                (uid, g_ids[0], c_ids[0], 2, 42.00, 84.00),
            )
            cur.execute(
                """
                INSERT INTO sales_orders (user_id, garment_id, customer_id, qty, unit_price, total_amount, order_date, status, notes)
                VALUES (%s, %s, %s, %s, %s, %s, CURDATE(), 'RESERVED', 'Held for weekend fitting')
                """,
                (uid, g_ids[2], c_ids[1], 1, 76.00, 76.00),
            )
        conn.commit()
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not seed sample data: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def authenticate_user(username, password):
    clean_user = (username or "").strip().lower()
    if not clean_user or not password:
        raise TrackerError("Please enter both username and password.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT id, username, password_hash FROM users WHERE LOWER(username) = %s", (clean_user,))
        user = cur.fetchone()
        if not user or not _verify_password(password, user["password_hash"]):
            raise TrackerError("Invalid username or password.")
        return {"id": user["id"], "username": user["username"]}
    except Error as err:
        raise TrackerError(f"Login failed: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def register_user(username, password):
    clean_user = (username or "").strip().lower()
    if len(clean_user) < 3 or " " in clean_user:
        raise TrackerError("Username must be at least 3 characters with no spaces.")
    if len(password or "") < 6:
        raise TrackerError("Password must be at least 6 characters.")

    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
            (clean_user, _hash_password(password)),
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": clean_user}
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError("That username is already taken.") from err
        raise TrackerError(f"Could not create account: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not create account: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def fetch_all(user_id):
    uid = int(user_id)
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("""
            SELECT c.id, c.code_no, c.full_name, c.customer_tier, c.contact, c.email,
                   COUNT(o.id) AS total_orders,
                   COALESCE(SUM(CASE WHEN o.status = 'COMPLETED' THEN o.total_amount ELSE 0 END), 0) AS total_spent
            FROM customers c
            LEFT JOIN sales_orders o ON o.customer_id = c.id AND o.user_id = %s
            WHERE c.user_id = %s
            GROUP BY c.id, c.code_no, c.full_name, c.customer_tier, c.contact, c.email
            ORDER BY c.full_name, c.id
        """, (uid, uid))
        customers = cur.fetchall()
        for c in customers:
            c["total_orders"] = int(c["total_orders"] or 0)
            c["total_spent"] = float(c["total_spent"] or 0.0)

        cur.execute("""
            SELECT id, item_code, name, category, size, color,
                   unit_price, stock_qty, reorder_level,
                   CASE
                       WHEN stock_qty <= 0 THEN 'Out of Stock'
                       WHEN stock_qty <= reorder_level THEN 'Low Stock'
                       ELSE 'In Stock'
                   END AS stock_status
            FROM garments
            WHERE user_id = %s
            ORDER BY name, id
        """, (uid,))
        garments = cur.fetchall()
        for g in garments:
            g["unit_price"] = float(g["unit_price"] or 0.0)
            g["stock_qty"] = int(g["stock_qty"] or 0)
            g["reorder_level"] = int(g["reorder_level"] or 0)

        cur.execute("""
            SELECT o.id, o.garment_id, o.customer_id,
                   g.item_code, g.name AS garment_name, g.category, g.size, g.color,
                   c.code_no AS customer_code, c.full_name AS customer_name, c.customer_tier,
                   c.contact AS customer_phone, c.email AS customer_email,
                   o.qty, o.unit_price, o.total_amount,
                   CAST(o.order_date AS CHAR) AS order_date,
                   o.status, o.notes
            FROM sales_orders o
            JOIN garments g ON g.id = o.garment_id AND g.user_id = %s
            JOIN customers c ON c.id = o.customer_id AND c.user_id = %s
            WHERE o.user_id = %s
            ORDER BY (o.status = 'RESERVED') DESC, o.order_date DESC, o.id DESC
        """, (uid, uid, uid))
        orders = cur.fetchall()
        for o in orders:
            o["qty"] = int(o["qty"] or 0)
            o["unit_price"] = float(o["unit_price"] or 0.0)
            o["total_amount"] = float(o["total_amount"] or 0.0)

        return {"customers": customers, "garments": garments, "orders": orders}
    except Error as err:
        raise TrackerError(f"Could not load records: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def add_customer(user_id, code_no, full_name, customer_tier, contact, email):
    clean_code = (code_no or "").strip().upper()
    clean_name = (full_name or "").strip()
    if not clean_code or not clean_name:
        raise TrackerError("Customer code and full name are required.")
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            """
            INSERT INTO customers (user_id, code_no, full_name, customer_tier, contact, email)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                int(user_id),
                clean_code,
                clean_name,
                (customer_tier or "").strip() or "Regular",
                (contact or "").strip(),
                (email or "").strip(),
            ),
        )
        conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError(f"Customer code '{clean_code}' already exists.") from err
        raise TrackerError(f"Database error: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def update_customer(user_id, customer_id, code_no, full_name, customer_tier, contact, email):
    clean_code = (code_no or "").strip().upper()
    clean_name = (full_name or "").strip()
    if not clean_code or not clean_name:
        raise TrackerError("Customer code and full name are required.")
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            """
            UPDATE customers
            SET code_no = %s, full_name = %s, customer_tier = %s, contact = %s, email = %s
            WHERE id = %s AND user_id = %s
            """,
            (
                clean_code,
                clean_name,
                (customer_tier or "").strip() or "Regular",
                (contact or "").strip(),
                (email or "").strip(),
                int(customer_id),
                int(user_id),
            ),
        )
        if cur.rowcount == 0:
            raise TrackerError("Customer not found.")
        conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError(f"Customer code '{clean_code}' already exists.") from err
        raise TrackerError(f"Database error: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def delete_customer(user_id, customer_id):
    uid, cid = int(user_id), int(customer_id)
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "SELECT COUNT(*) FROM sales_orders WHERE customer_id = %s AND user_id = %s AND status = 'RESERVED'",
            (cid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete customer with active reserved items.")

        cur.execute(
            "SELECT COUNT(*) FROM sales_orders WHERE customer_id = %s AND user_id = %s",
            (cid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete customer because they have past order records.")

        cur.execute("DELETE FROM customers WHERE id = %s AND user_id = %s", (cid, uid))
        if cur.rowcount == 0:
            raise TrackerError("Customer not found.")
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not delete customer: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def add_garment(user_id, item_code, name, category, size, color, unit_price, stock_qty, reorder_level=3):
    clean_code = (item_code or "").strip().upper()
    clean_name = (name or "").strip()
    if not clean_code or not clean_name:
        raise TrackerError("Item code and garment name are required.")
    price = _parse_price(unit_price, "Unit price")
    qty = _parse_positive_int(stock_qty, "Stock quantity", allow_zero=True)
    reorder = _parse_positive_int(reorder_level, "Reorder level", allow_zero=True)

    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            """
            INSERT INTO garments (user_id, item_code, name, category, size, color, unit_price, stock_qty, reorder_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                int(user_id),
                clean_code,
                clean_name,
                (category or "").strip() or "Tops",
                (size or "").strip() or "M",
                (color or "").strip() or "Black",
                price,
                qty,
                reorder,
            ),
        )
        conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError(f"Item code '{clean_code}' already exists.") from err
        raise TrackerError(f"Database error: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def update_garment(user_id, garment_id, name, category, size, color, unit_price, stock_qty, reorder_level):
    uid, gid = int(user_id), int(garment_id)
    clean_name = (name or "").strip()
    if not clean_name:
        raise TrackerError("Garment name is required.")
    price = _parse_price(unit_price, "Unit price")
    qty = _parse_positive_int(stock_qty, "Stock quantity", allow_zero=True)
    reorder = _parse_positive_int(reorder_level, "Reorder level", allow_zero=True)

    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            """
            UPDATE garments
            SET name = %s, category = %s, size = %s, color = %s,
                unit_price = %s, stock_qty = %s, reorder_level = %s
            WHERE id = %s AND user_id = %s
            """,
            (
                clean_name,
                (category or "").strip() or "Tops",
                (size or "").strip() or "M",
                (color or "").strip() or "Black",
                price,
                qty,
                reorder,
                gid,
                uid,
            ),
        )
        if cur.rowcount == 0:
            raise TrackerError("Garment not found.")
        conn.commit()
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def delete_garment(user_id, garment_id):
    uid, gid = int(user_id), int(garment_id)
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "SELECT COUNT(*) FROM sales_orders WHERE garment_id = %s AND user_id = %s",
            (gid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete garment because it appears in past sales/order records.")

        cur.execute("DELETE FROM garments WHERE id = %s AND user_id = %s", (gid, uid))
        if cur.rowcount == 0:
            raise TrackerError("Garment not found.")
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not delete garment: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def create_order(user_id, garment_id, customer_id, qty, order_date, status, notes, phone="", email=""):
    uid = int(user_id)
    gid = int(garment_id)
    cid = int(customer_id)
    order_qty = _parse_positive_int(qty, "Quantity")
    o_dt = _parse_iso_date(order_date, "Order date")
    if status not in ("COMPLETED", "RESERVED"):
        raise TrackerError("Initial order status must be COMPLETED or RESERVED.")

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT stock_qty, unit_price FROM garments WHERE id = %s AND user_id = %s FOR UPDATE",
            (gid, uid),
        )
        garment = cur.fetchone()
        if not garment:
            raise TrackerError("Selected garment not found.")
        if int(garment["stock_qty"]) < order_qty:
            raise TrackerError(f"Only {garment['stock_qty']} unit(s) currently in stock.")

        cur.execute("SELECT id FROM customers WHERE id = %s AND user_id = %s", (cid, uid))
        if not cur.fetchone():
            raise TrackerError("Selected customer not found.")

        unit_price = round(float(garment["unit_price"]), 2)
        total_amount = round(unit_price * order_qty, 2)
        new_stock = int(garment["stock_qty"]) - order_qty

        cur.execute("UPDATE garments SET stock_qty = %s WHERE id = %s AND user_id = %s", (new_stock, gid, uid))
        if (phone or "").strip() or (email or "").strip():
            cur.execute(
                "UPDATE customers SET contact = %s, email = %s WHERE id = %s AND user_id = %s",
                ((phone or "").strip(), (email or "").strip(), cid, uid),
            )
        cur.execute(
            """
            INSERT INTO sales_orders (user_id, garment_id, customer_id, qty, unit_price, total_amount, order_date, status, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (uid, gid, cid, order_qty, unit_price, total_amount, o_dt.isoformat(), status, (notes or "").strip()),
        )
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not create order: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def complete_reserved_order(user_id, order_id):
    uid, oid = int(user_id), int(order_id)
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT status FROM sales_orders WHERE id = %s AND user_id = %s FOR UPDATE", (oid, uid))
        row = cur.fetchone()
        if not row:
            raise TrackerError("Order record not found.")
        if row["status"] != "RESERVED":
            raise TrackerError("Only RESERVED orders can be marked completed.")
        cur.execute("UPDATE sales_orders SET status = 'COMPLETED' WHERE id = %s AND user_id = %s", (oid, uid))
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not complete order: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def return_order(user_id, order_id):
    uid, oid = int(user_id), int(order_id)
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT garment_id, qty, status FROM sales_orders WHERE id = %s AND user_id = %s FOR UPDATE",
            (oid, uid),
        )
        row = cur.fetchone()
        if not row:
            raise TrackerError("Order record not found.")
        if row["status"] == "RETURNED":
            raise TrackerError("This order has already been returned.")

        cur.execute("UPDATE sales_orders SET status = 'RETURNED' WHERE id = %s AND user_id = %s", (oid, uid))
        cur.execute(
            "UPDATE garments SET stock_qty = stock_qty + %s WHERE id = %s AND user_id = %s",
            (int(row["qty"]), int(row["garment_id"]), uid),
        )
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not return order: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def update_order_notes(user_id, order_id, notes):
    uid, oid = int(user_id), int(order_id)
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "UPDATE sales_orders SET notes = %s WHERE id = %s AND user_id = %s",
            ((notes or "").strip(), oid, uid),
        )
        if cur.rowcount == 0:
            raise TrackerError("Order record not found.")
        conn.commit()
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not update order: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def delete_order(user_id, order_id):
    uid, oid = int(user_id), int(order_id)
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT garment_id, qty, status FROM sales_orders WHERE id = %s AND user_id = %s FOR UPDATE",
            (oid, uid),
        )
        row = cur.fetchone()
        if not row:
            raise TrackerError("Order record not found.")

        if row["status"] in ("COMPLETED", "RESERVED"):
            cur.execute(
                "UPDATE garments SET stock_qty = stock_qty + %s WHERE id = %s AND user_id = %s",
                (int(row["qty"]), int(row["garment_id"]), uid),
            )
        cur.execute("DELETE FROM sales_orders WHERE id = %s AND user_id = %s", (oid, uid))
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not delete order: {err.msg}") from err
    finally:
        cur.close()
        conn.close()