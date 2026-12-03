from datetime import date
import hashlib
import os
import secrets
import mysql.connector
from mysql.connector import Error


class TrackerError(Exception):
    """User-friendly validation or database error."""


def _get_db_name():
    return os.getenv("MYSQL_DATABASE", "borrow_tracker_db").strip() or "borrow_tracker_db"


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


def _parse_positive_int(value, label):
    try:
        num = int(str(value).strip())
    except (TypeError, ValueError) as err:
        raise TrackerError(f"{label} must be a whole number.") from err
    if num < 1:
        raise TrackerError(f"{label} must be at least 1.")
    return num


def _to_date(val):
    if isinstance(val, date):
        return val
    return date.fromisoformat(str(val)[:10])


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
            CREATE TABLE IF NOT EXISTS borrowers (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                code_no VARCHAR(40) NOT NULL,
                full_name VARCHAR(120) NOT NULL,
                group_dept VARCHAR(100) DEFAULT 'General',
                contact VARCHAR(80) DEFAULT '',
                UNIQUE KEY uq_user_borrower_code (user_id, code_no),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                asset_code VARCHAR(40) NOT NULL,
                title VARCHAR(150) NOT NULL,
                asset_type ENUM('Book', 'Equipment') NOT NULL DEFAULT 'Book',
                category VARCHAR(80) NOT NULL DEFAULT 'General',
                location VARCHAR(100) DEFAULT 'Main Shelf',
                total_qty INT NOT NULL DEFAULT 1,
                available_qty INT NOT NULL DEFAULT 1,
                condition_status VARCHAR(40) NOT NULL DEFAULT 'Good',
                UNIQUE KEY uq_user_asset_code (user_id, asset_code),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS borrow_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                asset_id INT NOT NULL,
                borrower_id INT NOT NULL,
                qty_borrowed INT NOT NULL DEFAULT 1,
                borrowed_date DATE NOT NULL,
                due_date DATE NOT NULL,
                returned_date DATE NULL,
                status ENUM('BORROWED', 'RETURNED') NOT NULL DEFAULT 'BORROWED',
                notes VARCHAR(255) DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE RESTRICT,
                FOREIGN KEY (borrower_id) REFERENCES borrowers(id) ON DELETE RESTRICT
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
            ("librarian", _hash_password("BorBook123!")),
        )
        uid = cur.lastrowid

        cur.executemany(
            "INSERT INTO borrowers (user_id, code_no, full_name, group_dept, contact) VALUES (%s, %s, %s, %s, %s)",
            [
                (uid, "BRW-01", "Camille Santos", "BSIT 2A", "0917-501-1101"),
                (uid, "BRW-02", "Daniel Mendoza", "Faculty - Computing", "0917-501-1102"),
                (uid, "BRW-03", "Patricia Lim", "Library / Lab Staff", "0917-501-1103"),
            ],
        )
        cur.execute("SELECT id FROM borrowers WHERE user_id = %s ORDER BY id", (uid,))
        b_ids = [r[0] for r in cur.fetchall()]

        cur.executemany(
            """
            INSERT INTO assets (user_id, asset_code, title, asset_type, category, location, total_qty, available_qty, condition_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (uid, "BK-101", "Computer Networks (Tanenbaum)", "Book", "Networking", "Shelf A-1", 5, 3, "Good"),
                (uid, "BK-102", "Database System Concepts", "Book", "Databases", "Shelf A-2", 4, 4, "Good"),
                (uid, "EQ-201", "HDMI Projector & Remote", "Equipment", "AV Gear", "Cabinet B-1", 3, 2, "Good"),
                (uid, "EQ-202", "Crimping & LAN Tester Kit", "Equipment", "Lab Tools", "Cabinet B-2", 6, 6, "Good"),
            ],
        )
        cur.execute("SELECT id FROM assets WHERE user_id = %s ORDER BY id", (uid,))
        a_ids = [r[0] for r in cur.fetchall()]

        if len(a_ids) >= 3 and len(b_ids) >= 2:
            cur.execute(
                """
                INSERT INTO borrow_records (user_id, asset_id, borrower_id, qty_borrowed, borrowed_date, due_date, returned_date, status, notes)
                VALUES (%s, %s, %s, %s, CURDATE() - INTERVAL 9 DAY, CURDATE() - INTERVAL 2 DAY, NULL, 'BORROWED', 'Overdue review loan')
                """,
                (uid, a_ids[0], b_ids[0], 2),
            )
            cur.execute(
                """
                INSERT INTO borrow_records (user_id, asset_id, borrower_id, qty_borrowed, borrowed_date, due_date, returned_date, status, notes)
                VALUES (%s, %s, %s, %s, CURDATE() - INTERVAL 2 DAY, CURDATE() + INTERVAL 5 DAY, NULL, 'BORROWED', 'Class presentation')
                """,
                (uid, a_ids[2], b_ids[1], 1),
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
            SELECT b.id, b.code_no, b.full_name, b.group_dept, b.contact,
                   COUNT(r.id) AS total_loans,
                   SUM(CASE WHEN r.status = 'BORROWED' THEN 1 ELSE 0 END) AS active_loans
            FROM borrowers b
            LEFT JOIN borrow_records r ON r.borrower_id = b.id AND r.user_id = %s
            WHERE b.user_id = %s
            GROUP BY b.id, b.code_no, b.full_name, b.group_dept, b.contact
            ORDER BY b.full_name, b.id
        """, (uid, uid))
        borrowers = cur.fetchall()
        for b in borrowers:
            b["active_loans"] = int(b["active_loans"] or 0)
            b["total_loans"] = int(b["total_loans"] or 0)

        cur.execute("""
            SELECT id, asset_code, title, asset_type, category, location,
                   total_qty, available_qty,
                   GREATEST(total_qty - available_qty, 0) AS borrowed_qty,
                   condition_status
            FROM assets
            WHERE user_id = %s
            ORDER BY title, id
        """, (uid,))
        assets = cur.fetchall()

        cur.execute("""
            SELECT r.id, r.asset_id, r.borrower_id,
                   a.asset_code, a.title AS asset_title, a.asset_type,
                   b.code_no AS borrower_code, b.full_name AS borrower_name, b.group_dept,
                   r.qty_borrowed,
                   CAST(r.borrowed_date AS CHAR) AS borrowed_date,
                   CAST(r.due_date AS CHAR) AS due_date,
                   CAST(r.returned_date AS CHAR) AS returned_date,
                   r.status, r.notes,
                   CASE
                       WHEN r.status = 'BORROWED' AND r.due_date < CURDATE() THEN 'OVERDUE'
                       WHEN r.status = 'BORROWED' THEN 'BORROWED'
                       ELSE 'RETURNED'
                   END AS display_status
            FROM borrow_records r
            JOIN assets a ON a.id = r.asset_id AND a.user_id = %s
            JOIN borrowers b ON b.id = r.borrower_id AND b.user_id = %s
            WHERE r.user_id = %s
            ORDER BY (r.status = 'BORROWED' AND r.due_date < CURDATE()) DESC,
                     (r.status = 'BORROWED') DESC,
                     r.id DESC
        """, (uid, uid, uid))
        records = cur.fetchall()

        return {"borrowers": borrowers, "assets": assets, "records": records}
    except Error as err:
        raise TrackerError(f"Could not load records: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def add_borrower(user_id, code_no, full_name, group_dept, contact):
    clean_code = (code_no or "").strip().upper()
    clean_name = (full_name or "").strip()
    if not clean_code or not clean_name:
        raise TrackerError("Borrower ID/Code and full name are required.")
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "INSERT INTO borrowers (user_id, code_no, full_name, group_dept, contact) VALUES (%s, %s, %s, %s, %s)",
            (int(user_id), clean_code, clean_name, (group_dept or "").strip() or "General", (contact or "").strip()),
        )
        conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError(f"Borrower code '{clean_code}' already exists.") from err
        raise TrackerError(f"Database error: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def update_borrower(user_id, borrower_id, code_no, full_name, group_dept, contact):
    clean_code = (code_no or "").strip().upper()
    clean_name = (full_name or "").strip()
    if not clean_code or not clean_name:
        raise TrackerError("Borrower ID/Code and full name are required.")
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            """
            UPDATE borrowers
            SET code_no = %s, full_name = %s, group_dept = %s, contact = %s
            WHERE id = %s AND user_id = %s
            """,
            (clean_code, clean_name, (group_dept or "").strip() or "General", (contact or "").strip(),
             int(borrower_id), int(user_id)),
        )
        if cur.rowcount == 0:
            raise TrackerError("Borrower not found.")
        conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError(f"Borrower code '{clean_code}' already exists.") from err
        raise TrackerError(f"Database error: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def delete_borrower(user_id, borrower_id):
    uid, bid = int(user_id), int(borrower_id)
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "SELECT COUNT(*) FROM borrow_records WHERE borrower_id = %s AND user_id = %s AND status = 'BORROWED'",
            (bid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete borrower with active unreturned items.")

        cur.execute(
            "SELECT COUNT(*) FROM borrow_records WHERE borrower_id = %s AND user_id = %s",
            (bid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete borrower because they have past borrow history records.")

        cur.execute("DELETE FROM borrowers WHERE id = %s AND user_id = %s", (bid, uid))
        if cur.rowcount == 0:
            raise TrackerError("Borrower not found.")
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not delete borrower: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def add_asset(user_id, asset_code, title, asset_type, category, location, total_qty, condition_status):
    clean_code = (asset_code or "").strip().upper()
    clean_title = (title or "").strip()
    if not clean_code or not clean_title:
        raise TrackerError("Code and title/name are required.")
    if asset_type not in ("Book", "Equipment"):
        raise TrackerError("Type must be Book or Equipment.")
    qty = _parse_positive_int(total_qty, "Total quantity")

    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            """
            INSERT INTO assets (user_id, asset_code, title, asset_type, category, location, total_qty, available_qty, condition_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (int(user_id), clean_code, clean_title, asset_type,
             (category or "").strip() or "General", (location or "").strip() or "Main Shelf",
             qty, qty, (condition_status or "").strip() or "Good"),
        )
        conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TrackerError(f"Code '{clean_code}' already exists.") from err
        raise TrackerError(f"Database error: {err.msg}") from err
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def update_asset(user_id, asset_id, title, asset_type, category, location, total_qty, condition_status):
    uid, aid = int(user_id), int(asset_id)
    clean_title = (title or "").strip()
    if not clean_title:
        raise TrackerError("Title/name is required.")
    if asset_type not in ("Book", "Equipment"):
        raise TrackerError("Type must be Book or Equipment.")
    new_total = _parse_positive_int(total_qty, "Total quantity")

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT total_qty, available_qty FROM assets WHERE id = %s AND user_id = %s FOR UPDATE", (aid, uid))
        row = cur.fetchone()
        if not row:
            raise TrackerError("Item not found.")

        borrowed_now = int(row["total_qty"]) - int(row["available_qty"])
        if new_total < borrowed_now:
            raise TrackerError(f"Total quantity cannot be less than currently borrowed units ({borrowed_now}).")

        new_avail = new_total - borrowed_now
        cur.execute(
            """
            UPDATE assets
            SET title = %s, asset_type = %s, category = %s, location = %s,
                total_qty = %s, available_qty = %s, condition_status = %s
            WHERE id = %s AND user_id = %s
            """,
            (clean_title, asset_type, (category or "").strip() or "General",
             (location or "").strip() or "Main Shelf", new_total, new_avail,
             (condition_status or "").strip() or "Good", aid, uid),
        )
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Database error: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def delete_asset(user_id, asset_id):
    uid, aid = int(user_id), int(asset_id)
    conn = get_connection()
    cur = conn.cursor(buffered=True)
    try:
        cur.execute(
            "SELECT COUNT(*) FROM borrow_records WHERE asset_id = %s AND user_id = %s AND status = 'BORROWED'",
            (aid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete an item that has active unreturned loans.")

        cur.execute(
            "SELECT COUNT(*) FROM borrow_records WHERE asset_id = %s AND user_id = %s",
            (aid, uid),
        )
        if cur.fetchone()[0] > 0:
            raise TrackerError("Cannot delete an item because it has past borrow history records.")

        cur.execute("DELETE FROM assets WHERE id = %s AND user_id = %s", (aid, uid))
        if cur.rowcount == 0:
            raise TrackerError("Item not found.")
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not delete item: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def create_borrow_record(user_id, asset_id, borrower_id, qty_borrowed, borrowed_date, due_date, notes):
    uid = int(user_id)
    aid = int(asset_id)
    bid = int(borrower_id)
    qty = _parse_positive_int(qty_borrowed, "Quantity borrowed")
    b_dt = _parse_iso_date(borrowed_date, "Borrowed date")
    d_dt = _parse_iso_date(due_date, "Due date")

    if d_dt < b_dt:
        raise TrackerError("Due date cannot be earlier than borrowed date.")

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT available_qty FROM assets WHERE id = %s AND user_id = %s FOR UPDATE", (aid, uid))
        asset = cur.fetchone()
        if not asset:
            raise TrackerError("Selected item not found.")
        if int(asset["available_qty"]) < qty:
            raise TrackerError(f"Only {asset['available_qty']} unit(s) available to borrow.")

        cur.execute("SELECT id FROM borrowers WHERE id = %s AND user_id = %s", (bid, uid))
        if not cur.fetchone():
            raise TrackerError("Selected borrower not found.")

        new_avail = int(asset["available_qty"]) - qty
        cur.execute("UPDATE assets SET available_qty = %s WHERE id = %s AND user_id = %s", (new_avail, aid, uid))
        cur.execute(
            """
            INSERT INTO borrow_records (user_id, asset_id, borrower_id, qty_borrowed, borrowed_date, due_date, status, notes)
            VALUES (%s, %s, %s, %s, %s, %s, 'BORROWED', %s)
            """,
            (uid, aid, bid, qty, b_dt.isoformat(), d_dt.isoformat(), (notes or "").strip()),
        )
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not create borrow record: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def return_borrow_record(user_id, record_id, returned_date):
    uid, rid = int(user_id), int(record_id)
    ret_dt = _parse_iso_date(returned_date, "Return date")

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT asset_id, qty_borrowed, borrowed_date, status FROM borrow_records WHERE id = %s AND user_id = %s FOR UPDATE",
            (rid, uid),
        )
        rec = cur.fetchone()
        if not rec:
            raise TrackerError("Borrow record not found.")
        if rec["status"] == "RETURNED":
            raise TrackerError("This item has already been returned.")

        b_dt = _to_date(rec["borrowed_date"])
        if ret_dt < b_dt:
            raise TrackerError(
                f"Return date ({ret_dt.isoformat()}) cannot be earlier than borrowed date ({b_dt.isoformat()})."
            )

        cur.execute(
            "UPDATE borrow_records SET status = 'RETURNED', returned_date = %s WHERE id = %s AND user_id = %s",
            (ret_dt.isoformat(), rid, uid),
        )
        cur.execute(
            """
            UPDATE assets
            SET available_qty = LEAST(total_qty, available_qty + %s)
            WHERE id = %s AND user_id = %s
            """,
            (int(rec["qty_borrowed"]), int(rec["asset_id"]), uid),
        )
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not mark record returned: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def update_borrow_record(user_id, record_id, due_date, notes):
    uid, rid = int(user_id), int(record_id)
    d_dt = _parse_iso_date(due_date, "Due date")

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT borrowed_date FROM borrow_records WHERE id = %s AND user_id = %s", (rid, uid))
        row = cur.fetchone()
        if not row:
            raise TrackerError("Record not found.")

        b_dt = _to_date(row["borrowed_date"])
        if d_dt < b_dt:
            raise TrackerError(
                f"Due date ({d_dt.isoformat()}) cannot be earlier than borrowed date ({b_dt.isoformat()})."
            )

        cur.execute(
            "UPDATE borrow_records SET due_date = %s, notes = %s WHERE id = %s AND user_id = %s",
            (d_dt.isoformat(), (notes or "").strip(), rid, uid),
        )
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not update record: {err.msg}") from err
    finally:
        cur.close()
        conn.close()


def delete_borrow_record(user_id, record_id):
    uid, rid = int(user_id), int(record_id)
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT asset_id, qty_borrowed, status FROM borrow_records WHERE id = %s AND user_id = %s FOR UPDATE",
            (rid, uid),
        )
        rec = cur.fetchone()
        if not rec:
            raise TrackerError("Record not found.")

        if rec["status"] == "BORROWED":
            cur.execute(
                """
                UPDATE assets
                SET available_qty = LEAST(total_qty, available_qty + %s)
                WHERE id = %s AND user_id = %s
                """,
                (int(rec["qty_borrowed"]), int(rec["asset_id"]), uid),
            )
        cur.execute("DELETE FROM borrow_records WHERE id = %s AND user_id = %s", (rid, uid))
        conn.commit()
    except TrackerError:
        conn.rollback()
        raise
    except Error as err:
        conn.rollback()
        raise TrackerError(f"Could not delete record: {err.msg}") from err
    finally:
        cur.close()
        conn.close()