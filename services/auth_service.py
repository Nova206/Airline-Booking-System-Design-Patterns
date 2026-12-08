from werkzeug.security import generate_password_hash, check_password_hash
from patterns.singleton import Database


class AuthService:
    def __init__(self):
        self.db = Database()          # always the same object (Singleton)

    def ensure_admin(self):
        conn = self.db.connect()
        exists = conn.execute("SELECT id FROM users WHERE email = ?", ("admin@airport.kz",)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                ("Administrator", "admin@airport.kz", generate_password_hash("admin123")),
            )
            conn.commit()
        conn.close()

    def register(self, name, email, password):
        name, email = name.strip(), email.strip().lower()
        if len(name) < 2:
            return False, "Enter your name (at least 2 characters)"
        if "@" not in email:
            return False, "Enter a valid email"
        if len(password) < 4:
            return False, "Password must be at least 4 characters"

        conn = self.db.connect()
        if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            conn.close()
            return False, "A user with this email already exists"

        conn.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                     (name, email, generate_password_hash(password)))
        conn.commit()
        conn.close()
        return True, "Account created! Please log in."

    def login(self, email, password):
        conn = self.db.connect()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            return user
        return None

    def get_user(self, user_id):
        conn = self.db.connect()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return user

    def get_dashboard_stats(self, user_id):
        conn = self.db.connect()
        stats = {
            "bookings": conn.execute(
                "SELECT COUNT(*) FROM bookings WHERE user_id = ? AND status != 'cancelled'", (user_id,)).fetchone()[0],
            "spent": conn.execute(
                "SELECT COALESCE(SUM(total_price), 0) FROM bookings WHERE user_id = ? AND status = 'paid'",
                (user_id,)).fetchone()[0],
            "unread": conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", (user_id,)).fetchone()[0],
        }
        conn.close()
        return stats