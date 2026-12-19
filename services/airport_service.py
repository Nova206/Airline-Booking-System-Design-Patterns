import os
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from patterns.singleton import Database
from patterns.factory import get_creator
from patterns.decorator import BasicTicket, apply_services, service_catalog, SERVICE_CLASSES
from patterns.strategy import choose_strategy, calculate_age
from patterns.builder import BookingBuilder, BookingDirector
from patterns.state import BookingContext, FlightContext, InvalidTransition
from patterns.observer import Event, EventPublisher, NotificationObserver, LogObserver

CLASS_ORDER = ["Economy", "Comfort", "Business", "First"]
CLASS_LABELS = {"Economy": "Economy", "Comfort": "Comfort", "Business": "Business", "First": "First"}
STATUS_LABELS = {"scheduled": "Scheduled", "delayed": "Delayed", "departed": "Departed", "cancelled": "Cancelled"}
BOOKING_LABELS = {"created": "Awaiting payment", "paid": "Paid", "cancelled": "Cancelled"}

# Seat letters used in the aircraft seat map
SEAT_LETTERS = ("A", "B", "C", "D", "E", "F")

# Airport local timezone
AIRPORT_TIMEZONE = ZoneInfo("Asia/Almaty")

def current_almaty_time():
    """
    Returns the current date and time in Almaty.
    """
    return datetime.now(AIRPORT_TIMEZONE)


def departure_is_future(departure):
    """
    Checks whether the flight departure is still in the future.
    """
    if not departure:
        return False

    try:
        departure_time = datetime.fromisoformat(departure)
    except (TypeError, ValueError):
        return False

    if departure_time.tzinfo is not None:
        departure_time = departure_time.astimezone(AIRPORT_TIMEZONE)
        return departure_time > current_almaty_time()

    # Existing database stores Almaty time without timezone information.
    return departure_time > current_almaty_time().replace(tzinfo=None)

AIRLINE_LOGOS = {
    "Air Astana": "air-astana", "SCAT": "scat", "FlyArystan": "flyarystan",
    "Vietjet Qazaqstan": "vietjet", "VietJet Air": "vietjet",
    "China Southern": "china-southern", "China Eastern": "china-eastern", "Air China": "air-china",
    "Hainan Airlines": "hainan", "Uzbekistan Airways": "uzbekistan", "Turkish Airlines": "turkish",
    "Pegasus": "pegasus", "Azerbaijan Airlines": "azerbaijan", "Qatar Airways": "qatar",
    "Emirates": "emirates",
}


def money(value):
    return f"{int(value):,}".replace(",", " ") + " ₸"


def status_label(code):
    return STATUS_LABELS.get(code, code)


def booking_status_label(code):
    return BOOKING_LABELS.get(code, code)


def class_label(code):
    return CLASS_LABELS.get(code, code)


def services_text(raw):
    titles = [SERVICE_CLASSES[k].title for k in (raw or "").split(",") if k in SERVICE_CLASSES]
    return ", ".join(titles) or "—"


def parse_duration(text):
    """'4h 40m' -> 280 minutes (used for sorting)."""
    if not text:
        return 0
    d = re.search(r"(\d+)\s*d", text)
    h = re.search(r"(\d+)\s*h", text)
    m = re.search(r"(\d+)\s*m", text)
    return (int(d.group(1)) if d else 0) * 1440 + (int(h.group(1)) if h else 0) * 60 + (int(m.group(1)) if m else 0)


class AirportService:
    def __init__(self, static_folder, events=None):
        self.db = Database()
        self.static_folder = static_folder
        # Observer: the publisher is injected; by default the two standard observers are attached
        if events is None:
            events = EventPublisher()
            events.attach(NotificationObserver())
            events.attach(LogObserver())
        self.events = events

    # ---------- logos ----------
    def logo_path(self, airline):
        slug = AIRLINE_LOGOS.get(airline)
        if slug:
            for ext in (".svg", ".png", ".webp", ".jpg", ".jpeg"):
                rel = f"img/airlines/{slug}{ext}"
                if os.path.exists(os.path.join(self.static_folder, rel)):
                    return rel
        return "img/airlines/default.svg"

    # ---------- helpers ----------
    def _load_classes(self, conn, ids=None):
        data = {}
        if ids is None:
            rows = conn.execute("SELECT flight_id, class_name, price FROM flight_classes").fetchall()
        else:
            ids, rows = list(ids), []
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                marks = ",".join("?" * len(chunk))
                rows.extend(conn.execute(
                    f"SELECT flight_id, class_name, price FROM flight_classes WHERE flight_id IN ({marks})",
                    chunk).fetchall())
        for r in rows:
            data.setdefault(r["flight_id"], []).append({"name": r["class_name"], "price": r["price"]})
        for lst in data.values():
            lst.sort(key=lambda c: CLASS_ORDER.index(c["name"]) if c["name"] in CLASS_ORDER else 99)
        return data

    def _load_taken(self, conn):
        rows = conn.execute("""
            SELECT b.flight_id, COUNT(t.id) AS n
            FROM tickets t JOIN bookings b ON b.id = t.booking_id
            WHERE b.status != 'cancelled' GROUP BY b.flight_id""")
        return {r["flight_id"]: r["n"] for r in rows}

    def _build(self, rows, classes, taken):
        result = []
        for r in rows:
            f = dict(r)
            f["classes"] = classes.get(f["id"], [])
            f["dep_date"] = f["departure"][:10]
            f["dep_time"] = f["departure"][11:16]
            y, m, d = f["dep_date"].split("-")
            f["dep_date_fmt"] = f"{d}.{m}.{y}"
            f["duration_min"] = parse_duration(f["duration"])
            f["free_seats"] = f["total_seats"] - taken.get(f["id"], 0)
            result.append(f)
        return result

    # ---------- search ----------
    def get_filter_options(self):
        conn = self.db.connect()
        q = lambda sql: [r[0] for r in conn.execute(sql) if r[0]]
        options = {
            "origins": q("SELECT DISTINCT origin FROM flights ORDER BY origin"),
            "destinations": q("SELECT DISTINCT destination FROM flights ORDER BY destination"),
            "airlines": q("SELECT DISTINCT airline FROM flights ORDER BY airline"),
            "airports": q("SELECT DISTINCT dest_airport FROM flights ORDER BY dest_airport"),
        }
        row = conn.execute("SELECT MIN(substr(departure,1,10)), MAX(substr(departure,1,10)) FROM flights").fetchone()
        options["min_date"], options["max_date"] = row[0] or "", row[1] or ""
        conn.close()
        return options

    
    def search_flights(self, origin="", destination="", date="", kind="", airline="",
                       class_name="", direct_only=False, airport="", sort="departure"):

        current_time = current_almaty_time().strftime("%Y-%m-%d %H:%M")

        sql = "SELECT * FROM flights WHERE departure > ?"
        params = [current_time]

        if origin:
            sql += " AND origin = ?"
            params.append(origin)

        if destination:
            sql += " AND destination = ?"
            params.append(destination)

        if date:
            sql += " AND substr(departure, 1, 10) = ?"
            params.append(date)

        if kind == "domestic":
            sql += " AND is_international = 0"
        elif kind == "international":
            sql += " AND is_international = 1"

        if airline:
            sql += " AND airline = ?"
            params.append(airline)

        if airport:
            sql += " AND dest_airport = ?"
            params.append(airport)

        if direct_only:
            sql += " AND stops = 0"

        conn = self.db.connect()
        rows = conn.execute(sql, params).fetchall()

        flights = self._build(
            rows,
            self._load_classes(conn, [r["id"] for r in rows]),
            self._load_taken(conn)
        )

        conn.close()

        result = []

        for f in flights:
            if not f["classes"]:
                continue

            if class_name:
                match = [c for c in f["classes"] if c["name"] == class_name]

                if not match:
                    continue

                f["price"] = match[0]["price"]
            else:
                f["price"] = min(c["price"] for c in f["classes"])

            result.append(f)

        if sort == "price":
            result.sort(key=lambda f: (f["price"], f["departure"]))
        elif sort == "duration":
            result.sort(key=lambda f: (f["duration_min"], f["departure"]))
        else:
            result.sort(key=lambda f: f["departure"])

        return result


    def get_flight(self, flight_id):
        conn = self.db.connect()
        row = conn.execute("SELECT * FROM flights WHERE id = ?", (flight_id,)).fetchone()
        flights = self._build([row], self._load_classes(conn, [row["id"]] if row else []), self._load_taken(conn)) if row else []
        conn.close()
        return flights[0] if flights else None

    # ---------- seats ----------
    def get_taken_seats(self, flight_id):
        conn = self.db.connect()
        rows = conn.execute("""
            SELECT t.seat FROM tickets t JOIN bookings b ON b.id = t.booking_id
            WHERE b.flight_id = ? AND b.status != 'cancelled'""", (flight_id,)).fetchall()
        conn.close()
        return {r["seat"] for r in rows}

   
    def all_seats(self, flight, class_name):
        """Returns every seat in the selected class zone."""
        first, last = get_creator(class_name).create_ticket(0).zone
        rows = max(flight["total_seats"] // 6, 1)
        last = rows if last is None else min(last, rows)
        taken = self.get_taken_seats(flight["id"])
        return [
        {
            "number": f"{r}{letter}",
            "taken": f"{r}{letter}" in taken
        }
        for r in range(first, last + 1)
        for letter in ("D", "E", "F", "A", "B", "C")
    ]

    def free_seats(self, flight, class_name):
        """Returns only seats that are not taken."""
        return [
        seat["number"]
        for seat in self.all_seats(flight, class_name)
        if not seat["taken"]
    ]

    def class_info(self, flight):
        perks, free = {}, {}
        for c in flight["classes"]:
            perks[c["name"]] = get_creator(c["name"]).create_ticket(c["price"]).perks
            free[c["name"]] = len(self.free_seats(flight, c["name"]))
        return perks, free

    # ---------- price calculation ----------
    def calculate_price(self, flight, class_name, birth_date, service_keys):
        """fare (Factory) + services (Decorator) -> subtotal; discount (Strategy) from the subtotal."""
        base = next(c["price"] for c in flight["classes"] if c["name"] == class_name)
        is_intl = bool(flight["is_international"])

        ticket = get_creator(class_name).create_ticket(base)
        component = apply_services(BasicTicket(ticket, is_intl), service_keys)
        subtotal = component.cost()

        flight_day = date.fromisoformat(flight["dep_date"])
        strategy = choose_strategy(birth_date, flight_day, is_intl)
        discount = strategy.discount_amount(subtotal)
        return {
            "lines": component.lines(), "subtotal": subtotal,
            "age": calculate_age(birth_date, flight_day),
            "strategy": strategy.name, "percent": strategy.percent,
            "discount": discount, "total": subtotal - discount,
        }
    

    def validate_passengers(self, flight, class_name, raw):
        free = set(self.free_seats(flight, class_name))
        dep = date.fromisoformat(flight["dep_date"])
        is_intl = bool(flight["is_international"])

        seen, cleaned = set(), []

        # 1. Проверяем данные каждого пассажира
        for i, p in enumerate(raw, 1):
            name = p["name"].strip()

            if len(name) < 2:
                return False, f"Passenger {i}: enter the full name", raw

            try:
                birth = date.fromisoformat(p["birth"])
            except (ValueError, TypeError):
                return False, f"Passenger {i}: enter a valid date of birth", raw

            age = calculate_age(birth, dep)

            if birth > dep or age > 120:
                return False, f"Passenger {i}: date of birth is not realistic", raw

            seat = p["seat"]

            if seat not in free:
                return False, f"Passenger {i}: seat {seat or '-'} is not available", raw

            if seat in seen:
                return False, f"Seat {seat} is chosen twice", raw

            seen.add(seat)

            cleaned.append({
                "name": name,
                "birth": p["birth"],
                "seat": seat
            })

        # 2. Проверяем, есть ли взрослый пассажир (18+)
        adult_present = any(
            calculate_age(date.fromisoformat(p["birth"]), dep) >= 18
            for p in cleaned
        )

        # 3. Возрастное ограничение зависит от типа рейса
        age_limit = 18 if is_intl else 14

        # 4. Проверяем каждого пассажира младше установленного возраста
        for i, p in enumerate(cleaned, 1):
            birth = date.fromisoformat(p["birth"])
            age = calculate_age(birth, dep)

            if age < age_limit and not adult_present:
                if is_intl:
                    message = (
                        f"Passenger {i}: passengers under 18 must "
                        "travel with an adult (18+) on the same booking "
                        "for international flights."
                    )
                else:
                    message = (
                        f"Passenger {i}: children under 14 must "
                        "travel with an adult (18+) on the same booking "
                        "for domestic flights."
                    )

                return False, message, raw

        return True, "", cleaned


    def build_receipt(self, flight, draft):
        is_intl = bool(flight["is_international"])
        ticket = get_creator(draft["class_name"]).create_ticket(0)
        items, grand_total, grand_discount = [], 0, 0
        for i, p in enumerate(draft["passengers"]):
            keys = draft["services"].get(str(i), [])
            calc = self.calculate_price(flight, draft["class_name"], date.fromisoformat(p["birth"]), keys)
            items.append({"passenger": p, "calc": calc, "selected": keys,
                          "catalog": service_catalog(ticket, is_intl)})
            grand_total += calc["total"]
            grand_discount += calc["discount"]
        return {"items": items, "total": grand_total, "discount": grand_discount}

    # ---------- bookings (Builder + State + Observer) ----------
  
    def create_booking(self, user_id, flight, draft):
        """Builder assembles the booking, then it is saved to the database."""

        # Prevent booking flights that have already departed.
        if not departure_is_future(flight.get("departure")):
            return False, "This flight has already departed or its departure time has passed.", None
        # Revalidate passenger data and age restrictions before checkout.
        valid, message, cleaned = self.validate_passengers(
            flight,
            draft["class_name"],
            draft["passengers"]
        )

        if not valid:
            return False, message, None

        draft["passengers"] = cleaned
        free = set(self.free_seats(flight, draft["class_name"]))

        for p in draft["passengers"]:
            if p["seat"] not in free:
                return False, f"Seat {p['seat']} was just taken. Please choose another seat.", None

        builder = BookingBuilder(self.calculate_price)
        booking = BookingDirector(builder).construct(user_id, flight, draft)

        conn = self.db.connect()
        cur = conn.execute(
            """INSERT INTO bookings (user_id, flight_id, class_name, passengers_count,
               total_price, total_discount, status) VALUES (?,?,?,?,?,?, 'created')""",
            (booking.user_id, booking.flight["id"], booking.class_name, booking.count,
             booking.total_price, booking.total_discount))
        for p in booking.passengers:
            conn.execute(
                """INSERT INTO tickets (booking_id, full_name, birth_date, seat, services,
                   base_price, discount_percent, final_price) VALUES (?,?,?,?,?,?,?,?)""",
                (cur.lastrowid, p["name"], p["birth"], p["seat"], ",".join(p["services"]),
                 p["calc"]["subtotal"], p["calc"]["percent"], p["calc"]["total"]))
        conn.commit()
        conn.close()

        ref = f"BK{cur.lastrowid:05d}"
        title = f"{flight['flight_number']} {flight['origin']} → {flight['destination']} on {flight['dep_date_fmt']}"
        self.events.notify(Event(
            "booking", f"Booking {ref} created for flight {title}. Total: {money(booking.total_price)}. "
                       f"Please pay to confirm your tickets.", [user_id]))
        return True, f"Booking {ref} created. Please pay to confirm your tickets.", cur.lastrowid

    def _booking_action(self, booking_id, user_id, action):
        """pay / cancel through the State pattern, then publish an event (Observer)."""
        conn = self.db.connect()
        b = conn.execute("SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, user_id)).fetchone()
        if not b:
            conn.close()
            return False, "Booking not found"

        ctx = BookingContext(b["status"])
        try:
            new_status = getattr(ctx, action)()
        except InvalidTransition as e:
            conn.close()
            return False, str(e)

        fl = conn.execute(
            "SELECT * FROM flights WHERE id = ?",
            (b["flight_id"],)
        ).fetchone()

        if fl["status"] in ("departed", "cancelled"):
            conn.close()
            return False, "The flight has already departed or was cancelled"

        if action == "pay" and not departure_is_future(fl["departure"]):
            conn.close()
            return False, "Payment is unavailable because the flight departure time has passed."

        conn.execute("UPDATE bookings SET status = ? WHERE id = ?", (new_status, booking_id))
        conn.commit()
        conn.close()

        ref = f"BK{booking_id:05d}"
        when = datetime.fromisoformat(fl["departure"])
        title = f"{fl['flight_number']} {fl['origin']} → {fl['destination']} ({when:%d.%m.%Y %H:%M})"

        if action == "pay":
            self.events.notify(Event("payment", f"Payment received: {money(b['total_price'])}. "
                                                f"Booking {ref} for flight {title} is confirmed.", [user_id]))
            return True, f"Payment received. Booking {ref} is confirmed."

        if b["status"] == "paid":
            self.events.notify(Event("refund", f"Booking {ref} for flight {title} was cancelled. "
                                               f"Refund of {money(b['total_price'])} will be returned (demo).", [user_id]))
            return True, f"Booking {ref} cancelled. Refund of {money(b['total_price'])} will be returned (demo)."

        self.events.notify(Event("booking", f"Booking {ref} for flight {title} was cancelled.", [user_id]))
        return True, f"Booking {ref} cancelled."

    def pay_booking(self, booking_id, user_id):
        return self._booking_action(booking_id, user_id, "pay")

    def cancel_booking(self, booking_id, user_id):
        return self._booking_action(booking_id, user_id, "cancel")

    def list_user_bookings(self, user_id):
        conn = self.db.connect()
        rows = conn.execute("SELECT * FROM bookings WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
        tickets = conn.execute(
            """SELECT t.* FROM tickets t JOIN bookings b ON b.id = t.booking_id
               WHERE b.user_id = ? ORDER BY t.id""", (user_id,)).fetchall()
        conn.close()

        by_booking = {}
        for t in tickets:
            d = dict(t)
            d["ref"] = f"TK{d['id']:06d}"
            d["services_text"] = services_text(d["services"])
            by_booking.setdefault(d["booking_id"], []).append(d)

        flights, result = {}, []
        for r in rows:
            b = dict(r)
            if b["flight_id"] not in flights:
                flights[b["flight_id"]] = self.get_flight(b["flight_id"])
            b["flight"] = flights[b["flight_id"]]
            b["ref"] = f"BK{b['id']:05d}"
            b["created"] = b["created_at"][:16]
            b["tickets"] = by_booking.get(b["id"], [])
            state = BookingContext(b["status"]).state
            b["can_pay"] = state.can_pay and b["flight"]["status"] not in ("departed", "cancelled")
            b["can_cancel"] = state.can_cancel and b["flight"]["status"] != "departed"
            result.append(b)
        return result

    def get_ticket(self, ticket_id, user_id):
        conn = self.db.connect()

        row = conn.execute(
            """
            SELECT t.*, b.status AS booking_status, b.class_name, b.flight_id
            FROM tickets t
            JOIN bookings b ON b.id = t.booking_id
            WHERE t.id = ? AND b.user_id = ?
            """,
            (ticket_id, user_id)
        ).fetchone()

        conn.close()

        if not row:
            return None

        t = dict(row)
        fl = self.get_flight(t["flight_id"])

        t["ref"] = f"TK{t['id']:06d}"
        t["booking_ref"] = f"BK{t['booking_id']:05d}"

        # Используем сохранённые при оформлении суммы.
        saved_subtotal = t["base_price"]
        saved_total = t["final_price"]
        saved_discount = saved_subtotal - saved_total

        calc = {
            "lines": [
                ("Ticket and selected services", saved_subtotal)
            ],
            "subtotal": saved_subtotal,
            "percent": t["discount_percent"],
            "strategy": "Discount",
            "discount": saved_discount
        }

        return {
            "t": t,
            "fl": fl,
            "calc": calc
        }
    # ---------- admin ----------
    def list_admin_flights(self, date=""):
        sql, params = "SELECT * FROM flights", []
        if date:
            sql += " WHERE substr(departure,1,10) = ?"; params.append(date)
        sql += " ORDER BY departure, flight_number"
        conn = self.db.connect()
        rows = conn.execute(sql, params).fetchall()
        flights = self._build(rows, self._load_classes(conn, [r["id"] for r in rows]), self._load_taken(conn))
        conn.close()
        for f in flights:
            f["actions"] = FlightContext(f["status"]).actions     # allowed actions from the State
        return flights

    def set_status(self, flight_id, action, minutes=0):
        """Flight status change through State; passengers are informed through Observer."""
        conn = self.db.connect()
        fl = conn.execute("SELECT * FROM flights WHERE id = ?", (flight_id,)).fetchone()
        if not fl:
            conn.close()
            return False, "Flight not found"

        ctx = FlightContext(fl["status"])
        try:
            if action == "delay":
                if minutes < 5:
                    conn.close()
                    return False, "Delay must be at least 5 minutes"
                new_status = ctx.delay()
            elif action == "depart":
                new_status = ctx.depart()
            elif action == "cancel":
                new_status = ctx.cancel()
            elif action == "restore":
                new_status = ctx.restore()
            else:
                conn.close()
                return False, "Unknown action"
        except InvalidTransition as e:
            conn.close()
            return False, str(e)

        number = fl["flight_number"]
        when = datetime.fromisoformat(fl["departure"])
        title = f"Flight {number} {fl['origin']} → {fl['destination']} ({when:%d.%m.%Y %H:%M})"

        # passengers who have an active booking on this flight (found BEFORE any changes)
        passengers = [r["user_id"] for r in conn.execute(
            "SELECT DISTINCT user_id FROM bookings WHERE flight_id = ? AND status != 'cancelled'", (flight_id,))]
        events = []

        if action == "delay":
            conn.execute("UPDATE flights SET status = ?, delay_minutes = delay_minutes + ? WHERE id = ?",
                         (new_status, minutes, flight_id))
            msg = f"Flight {number} delayed by {minutes} min"
            new_dep = when + timedelta(minutes=fl["delay_minutes"] + minutes)
            events.append(Event("delay", f"{title} is delayed by {minutes} min. "
                                         f"New departure time: {new_dep:%d.%m.%Y %H:%M}.", passengers))
        elif action == "restore":
            conn.execute("UPDATE flights SET status = ?, delay_minutes = 0 WHERE id = ?", (new_status, flight_id))
            msg = f"Flight {number} is back to 'Scheduled'"
            events.append(Event("restore", f"{title} is back on schedule. "
                                           f"Departure time: {when:%d.%m.%Y %H:%M}.", passengers))
        else:
            conn.execute("UPDATE flights SET status = ? WHERE id = ?", (new_status, flight_id))
            msg = f"Flight {number} " + ("has departed" if action == "depart" else "cancelled")
            if action == "depart":
                events.append(Event("depart", f"{title} has departed. Have a nice flight!", passengers))

        if action == "cancel":
            events.append(Event("cancel", f"{title} was cancelled by the airline. "
                                          f"Your booking has been cancelled automatically.", passengers))
            cancelled = 0
            for b in conn.execute(
                    "SELECT id, status, user_id, total_price FROM bookings WHERE flight_id = ? AND status != 'cancelled'",
                    (flight_id,)).fetchall():
                conn.execute("UPDATE bookings SET status = ? WHERE id = ?",
                             (BookingContext(b["status"]).cancel(), b["id"]))
                cancelled += 1
                if b["status"] == "paid":
                    events.append(Event("refund", f"Refund of {money(b['total_price'])} for booking "
                                                  f"BK{b['id']:05d} will be returned (demo).", [b["user_id"]]))
            if cancelled:
                msg += f". {cancelled} booking(s) cancelled automatically"

        conn.commit()
        conn.close()

        # Observer: publish events only AFTER the database is committed and closed
        for event in events:
            self.events.notify(event)
        if passengers:
            msg += f". Passengers notified: {len(passengers)}"
        return True, msg

    # ---------- notifications ----------
    def get_notifications(self, user_id, limit=None):
        sql = "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        conn = self.db.connect()
        rows = conn.execute(sql, (user_id,)).fetchall()
        conn.close()
        result = []
        for r in rows:
            n = dict(r)
            n["time"] = n["created_at"][:16]
            result.append(n)
        return result

    def unread_count(self, user_id):
        conn = self.db.connect()
        n = conn.execute("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
                         (user_id,)).fetchone()[0]
        conn.close()
        return n

    def mark_read(self, user_id, notification_id=None):
        """One notification, or all of them if notification_id is None."""
        conn = self.db.connect()
        if notification_id is None:
            conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
        else:
            conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
                         (notification_id, user_id))
        conn.commit()
        conn.close()

    def add_flight(self, form):
        number = form.get("flight_number", "").strip().upper()
        airline = form.get("airline", "").strip()
        origin = form.get("origin", "").strip() or "Almaty"
        destination = form.get("destination", "").strip()
        day = form.get("date", "").strip()
        dep_time = form.get("dep_time", "").strip()
        arr_time = form.get("arr_time", "").strip()
        if not (number and airline and destination and day and dep_time and arr_time):
            return False, "Fill in all required fields"

        prices = {}
        for key, name in (("price_economy", "Economy"), ("price_comfort", "Comfort"),
                          ("price_business", "Business"), ("price_first", "First")):
            raw = form.get(key, "").strip()
            if raw:
                if not raw.isdigit() or int(raw) <= 0:
                    return False, "Prices must be positive numbers"
                prices[name] = int(raw)
        if not prices:
            return False, "Set a price for at least one class"

        try:
            offset = int(form.get("offset") or 0)
            stops = int(form.get("stops") or 0)
            seats = int(form.get("seats") or 150)
        except ValueError:
            return False, "Days, stops and seats must be numbers"

        conn = self.db.connect()
        cur = conn.execute(
            """INSERT INTO flights (flight_number, airline, origin, destination, dest_airport, departure,
               arrival, arrival_day_offset, duration, is_international, stops, layover_city,
               layover_duration, baggage, hand_luggage, total_seats)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (number, airline, origin, destination, form.get("dest_airport", "").strip().upper(),
             f"{day} {dep_time}", arr_time, offset, form.get("duration", "").strip(),
             1 if form.get("international") else 0, stops, form.get("layover_city", "").strip(),
             form.get("layover_duration", "").strip(), form.get("baggage", "").strip(),
             form.get("hand_luggage", "").strip(), seats),
        )
        for class_name, price in prices.items():
            conn.execute("INSERT INTO flight_classes (flight_id, class_name, price) VALUES (?,?,?)",
                         (cur.lastrowid, class_name, price))
        conn.commit()
        conn.close()
        return True, f"Flight {number} created"