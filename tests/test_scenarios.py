"""
Automatic tests of user scenarios.
Run from the project folder:   python -m unittest tests.test_scenarios -v -b
The tests use a TEMPORARY database, the real database/airport.db is not touched.
"""
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from patterns.singleton import Database

# --- make the Singleton use a temporary database file (before anything creates it) ---
TMP_DIR = tempfile.mkdtemp()
TEST_DB = os.path.join(TMP_DIR, "test_airport.db")


def _test_setup(self):
    self.path = TEST_DB
    self.create_tables()


Database._setup = _test_setup
Database._instance = None

from patterns.facade import AirportFacade
from patterns.factory import get_creator, BusinessTicket, EconomyTicket
from patterns.builder import BookingBuilder
from patterns.state import BookingContext, FlightContext, InvalidTransition
from patterns.observer import EventPublisher, Observer, Event

FACADE = None
TEST_DAY = None          # is calculated in setUpModule (a few days from today)


def born(years, extra_days=0):
    """Date of birth: the passenger is exactly `years` old on TEST_DAY (extra_days > 0 -> one day younger)."""
    d = date.fromisoformat(TEST_DAY)
    return d.replace(year=d.year - years) + timedelta(days=extra_days)


def setUpModule():
    global FACADE, TEST_DAY
    FACADE = AirportFacade(os.path.join(ROOT, "static"))
    # the search shows only future flights, so the test day must always be in the future
    today = datetime.now(ZoneInfo("Asia/Almaty")).date()
    options = FACADE.filter_options()
    day = max(today + timedelta(days=3), date.fromisoformat(options["min_date"]))
    TEST_DAY = min(day, date.fromisoformat(options["max_date"])).isoformat()


def tearDownModule():
    shutil.rmtree(TMP_DIR, ignore_errors=True)


class BaseCase(unittest.TestCase):
    def setUp(self):
        conn = Database().connect()
        conn.executescript("""
            DELETE FROM notifications;
            DELETE FROM tickets;
            DELETE FROM bookings;
            DELETE FROM users WHERE email != 'admin@airport.kz';
            UPDATE flights SET status = 'scheduled', delay_minutes = 0
                WHERE status != 'scheduled' OR delay_minutes != 0;
        """)
        conn.commit()
        conn.close()
        self.f = FACADE

    # ---------- helpers ----------
    def make_user(self, name):
        email = name.lower().replace(" ", "") + "@test.kz"
        ok, msg = self.f.register(name, email, "pass1234")
        self.assertTrue(ok, msg)
        return self.f.login(email, "pass1234")["id"]

    def domestic_flight(self, nth=0):
        r = self.f.search_flights(origin="Almaty", destination="Astana", date=TEST_DAY, class_name="Economy")
        return self.f.get_flight(r[nth]["id"])

    def intl_flight(self, destination="Seoul", class_name="Economy"):
        r = self.f.search_flights(origin="Almaty", destination=destination, date=TEST_DAY, class_name=class_name)
        return self.f.get_flight(r[0]["id"])

    def draft(self, fl, class_name, people, services=None):
        seats = self.f.free_seats(fl, class_name)
        return {"flight_id": fl["id"], "class_name": class_name, "count": len(people),
                "passengers": [{"name": n, "birth": b, "seat": seats[i]} for i, (n, b) in enumerate(people)],
                "services": services or {}}

    def price(self, fl, class_name):
        return next(c["price"] for c in fl["classes"] if c["name"] == class_name)


# =============== Scenario 1: accounts ===============
class Scenario1_Accounts(BaseCase):
    def test_register_login_logout_rules(self):
        ok, _ = self.f.register("Aigerim", "aigerim@test.kz", "secret1")
        self.assertTrue(ok)
        ok, msg = self.f.register("Aigerim 2", "AIGERIM@test.kz", "secret1")      # same email
        self.assertFalse(ok)
        self.assertIn("already exists", msg)
        ok, _ = self.f.register("Bob", "bob@test.kz", "123")                        # short password
        self.assertFalse(ok)
        self.assertIsNotNone(self.f.login("aigerim@test.kz", "secret1"))
        self.assertIsNone(self.f.login("aigerim@test.kz", "wrong"))

    def test_admin_exists_and_dashboard_is_empty(self):
        admin = self.f.login("admin@airport.kz", "admin123")
        self.assertEqual(admin["role"], "admin")
        uid = self.make_user("New Passenger")
        data = self.f.dashboard_data(uid)
        self.assertEqual(data["stats"]["bookings"], 0)
        self.assertEqual(data["stats"]["spent"], 0)
        self.assertEqual(data["notes"], [])


# =============== Scenario 2: search and filters ===============
class Scenario2_Search(BaseCase):
    def test_search_returns_only_future_flights(self):
        now = datetime.now(ZoneInfo("Asia/Almaty")).strftime("%Y-%m-%d %H:%M")
        r = self.f.search_flights(origin="Almaty", destination="Beijing")
        self.assertTrue(r)
        self.assertTrue(all(x["departure"] > now for x in r))

    def test_tokyo_has_no_direct_flights(self):
        self.assertEqual(self.f.search_flights(destination="Tokyo", direct_only=True), [])

    def test_airport_filter_and_kind(self):
        r = self.f.search_flights(destination="Seoul", airport="GMP")
        self.assertTrue(r)
        self.assertTrue(all(x["dest_airport"] == "GMP" for x in r))
        dom = self.f.search_flights(kind="domestic", date=TEST_DAY)
        self.assertTrue(dom)
        self.assertTrue(all(x["is_international"] == 0 for x in dom))

    def test_sort_by_price(self):
        r = self.f.search_flights(destination="Astana", date=TEST_DAY, sort="price")
        prices = [x["price"] for x in r]
        self.assertEqual(prices, sorted(prices))


# =============== Scenario 3: price calculation (Factory + Decorator + Strategy) ===============
class Scenario3_Pricing(BaseCase):
    def test_domestic_adult_and_child(self):
        fl = self.domestic_flight()
        base = self.price(fl, "Economy")
        adult = self.f.calculate_price(fl, "Economy", date(1995, 3, 10), [])
        self.assertEqual((adult["percent"], adult["total"]), (0, base))
        child = self.f.calculate_price(fl, "Economy", born(14), [])
        self.assertEqual(child["percent"], 40)
        self.assertEqual(child["total"], base - round(base * 40 / 100))

    def test_international_child_discount_and_age_borders(self):
        fl = self.intl_flight()
        base = self.price(fl, "Economy")
        c8 = self.f.calculate_price(fl, "Economy", born(8), [])
        self.assertEqual(c8["percent"], 20)
        self.assertEqual(c8["total"], base - round(base * 20 / 100))
        self.assertEqual(self.f.calculate_price(fl, "Economy", born(14), [])["percent"], 0)
        self.assertEqual(self.f.calculate_price(fl, "Economy", born(12), [])["percent"], 0)   # exactly 12
        self.assertEqual(self.f.calculate_price(fl, "Economy", born(12, 1), [])["percent"], 20)  # 11 years
        dom = self.domestic_flight()
        self.assertEqual(self.f.calculate_price(dom, "Economy", born(18, 1), [])["percent"], 40)  # 17 years
        self.assertEqual(self.f.calculate_price(dom, "Economy", born(18), [])["percent"], 0)   # exactly 18

    def test_services_prices(self):
        dom = self.domestic_flight()
        base = self.price(dom, "Economy")
        c = self.f.calculate_price(dom, "Economy", date(1990, 1, 1), ["baggage", "meal", "priority"])
        self.assertEqual(c["subtotal"], base + 7000 + 3500 + 2500)
        intl = self.intl_flight()
        c = self.f.calculate_price(intl, "Economy", date(1990, 1, 1), ["baggage"])
        self.assertEqual(c["subtotal"], self.price(intl, "Economy") + 15000)

    def test_discount_is_taken_from_total_with_services(self):
        dom = self.domestic_flight()
        base = self.price(dom, "Economy")
        c = self.f.calculate_price(dom, "Economy", born(14), ["baggage"])
        self.assertEqual(c["subtotal"], base + 7000)
        self.assertEqual(c["discount"], round((base + 7000) * 40 / 100))

    def test_business_includes_services(self):
        fl = self.intl_flight(class_name="Business")
        c = self.f.calculate_price(fl, "Business", date(1990, 1, 1), ["baggage", "meal", "priority"])
        self.assertEqual(c["subtotal"], self.price(fl, "Business"))


# =============== Scenario 4: booking life cycle (Builder + State) ===============
class Scenario4_Booking(BaseCase):
    def test_family_booking_pay_cancel(self):
        uid = self.make_user("Family Dad")
        fl = self.domestic_flight()
        d = self.draft(fl, "Economy", [("Dad Dadov", "1985-04-02"), ("Kid Dadov", born(10).isoformat())],
                       services={"0": ["baggage"]})
        ok, msg, bid = self.f.checkout(uid, fl, d)
        self.assertTrue(ok, msg)

        b = self.f.user_bookings(uid)[0]
        self.assertEqual(b["status"], "created")
        self.assertEqual(len(b["tickets"]), 2)
        expected = (self.f.calculate_price(fl, "Economy", date(1985, 4, 2), ["baggage"])["total"]
                    + self.f.calculate_price(fl, "Economy", born(10), [])["total"])
        self.assertEqual(b["total_price"], expected)

        taken = {p["seat"] for p in d["passengers"]}
        self.assertFalse(taken & set(self.f.free_seats(fl, "Economy")))     # seats are reserved

        ok, _ = self.f.pay_booking(bid, uid)
        self.assertTrue(ok)
        self.assertEqual(self.f.user_bookings(uid)[0]["status"], "paid")
        self.assertEqual(self.f.dashboard_data(uid)["stats"]["spent"], expected)
        ok, _ = self.f.pay_booking(bid, uid)                                 # paying twice is forbidden
        self.assertFalse(ok)

        ok, _ = self.f.cancel_booking(bid, uid)
        self.assertTrue(ok)
        self.assertTrue(taken <= set(self.f.free_seats(fl, "Economy")))     # seats are free again
        ok, msg = self.f.pay_booking(bid, uid)
        self.assertFalse(ok)
        self.assertIn("cancelled", msg)

    def test_same_seat_cannot_be_booked_twice(self):
        a, b = self.make_user("First Buyer"), self.make_user("Second Buyer")
        fl = self.domestic_flight()
        d1 = self.draft(fl, "Economy", [("Buyer One", "1990-01-01")])
        self.assertTrue(self.f.checkout(a, fl, d1)[0])
        d2 = self.draft(fl, "Economy", [("Buyer Two", "1991-02-02")])
        d2["passengers"][0]["seat"] = d1["passengers"][0]["seat"]
        ok, msg, _ = self.f.checkout(b, fl, d2)
        self.assertFalse(ok)
        self.assertIn("not available", msg)

    def test_builder_rejects_incomplete_booking(self):
        builder = BookingBuilder(lambda *a: {})
        with self.assertRaises(ValueError):
            builder.build()


# =============== Scenario 5: flight status and notifications (State + Observer) ===============
class Scenario5_Notifications(BaseCase):
    def kinds(self, uid):
        return [n["kind"] for n in self.f.notifications(uid)]

    def test_delay_notifies_only_passengers_of_the_flight(self):
        a, b, c = self.make_user("Pass A"), self.make_user("Pass B"), self.make_user("Pass C")
        fl = self.domestic_flight()
        self.assertTrue(self.f.checkout(a, fl, self.draft(fl, "Economy", [("Pass A", "1990-01-01")]))[0])
        self.assertTrue(self.f.checkout(b, fl, self.draft(fl, "Economy", [("Pass B", "1991-01-01")]))[0])

        ok, msg = self.f.set_flight_status(fl["id"], "delay", 45)
        self.assertTrue(ok)
        self.assertIn("Passengers notified: 2", msg)
        self.assertIn("delay", self.kinds(a))
        self.assertIn("delay", self.kinds(b))
        self.assertEqual(self.kinds(c), [])                                  # no booking, no message

        ok, _ = self.f.set_flight_status(fl["id"], "delay", 2)               # too short
        self.assertFalse(ok)
        ok, _ = self.f.set_flight_status(fl["id"], "restore")
        self.assertTrue(ok)
        self.assertIn("restore", self.kinds(a))

    def test_cancelled_flight_cancels_bookings_and_refunds_paid_ones(self):
        a, b = self.make_user("Paid Pass"), self.make_user("Unpaid Pass")
        fl = self.domestic_flight(1)
        ok, _, bid_a = self.f.checkout(a, fl, self.draft(fl, "Economy", [("Paid Pass", "1990-01-01")]))
        self.assertTrue(ok)
        self.assertTrue(self.f.checkout(b, fl, self.draft(fl, "Economy", [("Unpaid Pass", "1991-01-01")]))[0])
        self.f.pay_booking(bid_a, a)

        ok, _ = self.f.set_flight_status(fl["id"], "cancel")
        self.assertTrue(ok)
        self.assertEqual(self.f.user_bookings(a)[0]["status"], "cancelled")
        self.assertEqual(self.f.user_bookings(b)[0]["status"], "cancelled")
        self.assertIn("cancel", self.kinds(a))
        self.assertIn("refund", self.kinds(a))
        self.assertNotIn("refund", self.kinds(b))                            # nothing was paid

        ok, _ = self.f.set_flight_status(fl["id"], "delay", 30)              # State: final status
        self.assertFalse(ok)

    def test_departed_flight_is_final(self):
        fl = self.domestic_flight(2)
        self.assertTrue(self.f.set_flight_status(fl["id"], "depart")[0])
        self.assertFalse(self.f.set_flight_status(fl["id"], "delay", 30)[0])
        self.assertFalse(self.f.set_flight_status(fl["id"], "cancel")[0])


# =============== Scenario 6: access control and "read" marks ===============
class Scenario6_Access(BaseCase):
    def test_foreign_ticket_and_booking_are_hidden(self):
        a, b = self.make_user("Owner One"), self.make_user("Stranger Two")
        fl = self.domestic_flight()
        ok, _, bid = self.f.checkout(a, fl, self.draft(fl, "Economy", [("Owner One", "1990-01-01")]))
        ticket_id = self.f.user_bookings(a)[0]["tickets"][0]["id"]
        self.assertIsNotNone(self.f.get_ticket(ticket_id, a))
        self.assertIsNone(self.f.get_ticket(ticket_id, b))
        ok, _ = self.f.pay_booking(bid, b)
        self.assertFalse(ok)
        ok, _ = self.f.cancel_booking(bid, b)
        self.assertFalse(ok)

    def test_mark_as_read_only_for_the_owner(self):
        a, b = self.make_user("Reader A"), self.make_user("Reader B")
        fl = self.domestic_flight()
        self.f.checkout(a, fl, self.draft(fl, "Economy", [("Reader A", "1990-01-01")]))
        self.f.set_flight_status(fl["id"], "delay", 30)
        before = self.f.unread_count(a)
        self.assertEqual(before, 2)
        nid = self.f.notifications(a)[0]["id"]
        self.f.mark_read(b, nid)                                             # not his notification
        self.assertEqual(self.f.unread_count(a), before)
        self.f.mark_read(a, nid)
        self.assertEqual(self.f.unread_count(a), before - 1)
        self.f.mark_read(a)
        self.assertEqual(self.f.unread_count(a), 0)


# =============== Scenario 7: every city pair has flights ===============
class Scenario7_Coverage(BaseCase):
    def test_every_city_pair_has_enough_flights(self):
        cities = self.f.filter_options()["origins"]
        self.assertGreaterEqual(len(cities), 15)
        for a in cities:
            for b in cities:
                if a == b:
                    continue
                r = self.f.search_flights(origin=a, destination=b, date=TEST_DAY)
                count = lambda name: sum(any(c["name"] == name for c in f["classes"]) for f in r)
                self.assertGreaterEqual(count("Economy"), 5, f"{a}-{b} Economy")
                self.assertGreaterEqual(count("Comfort"), 3, f"{a}-{b} Comfort")
                self.assertGreaterEqual(count("Business"), 4, f"{a}-{b} Business")


# =============== Scenario 8: business rules (past flights, terms, service prices, children) ===============
class Scenario8_Rules(BaseCase):
    def test_booking_of_a_departed_flight_is_rejected(self):
        uid = self.make_user("Late Passenger")
        fl = self.domestic_flight()
        d = self.draft(fl, "Economy", [("Late Passenger", "1990-01-01")])
        past = dict(fl, departure="2020-01-01 10:00")                         # departure time has passed
        ok, msg, _ = self.f.checkout(uid, past, d)
        self.assertFalse(ok)
        self.assertIn("already departed", msg)
        self.assertEqual(self.f.user_bookings(uid), [])                       # nothing was saved

    def test_terms_must_be_accepted_before_checkout(self):
        import app as web                                                    # Flask app (uses the same test database)
        uid = self.make_user("Terms Tester")
        fl = self.domestic_flight()
        d = self.draft(fl, "Economy", [("Terms Tester", "1990-01-01")])
        client = web.app.test_client()
        with client.session_transaction() as sess:
            sess["user_id"], sess["role"], sess["draft"] = uid, "passenger", d
        url = f"/book/{fl['id']}/terms"

        client.post(url, data={})                                            # checkbox is not ticked
        self.assertEqual(self.f.user_bookings(uid), [])                      # no booking was created

        client.post(url, data={"terms_accepted": "yes"})                     # checkbox is ticked
        self.assertEqual(len(self.f.user_bookings(uid)), 1)

    def test_admin_service_price_is_used_in_calculation(self):
        dom = self.domestic_flight()
        base = self.price(dom, "Economy")
        conn = Database().connect()
        conn.execute("UPDATE service_prices SET price_dom = 9000 WHERE service_key = 'baggage'")
        conn.commit()
        try:
            c = self.f.calculate_price(dom, "Economy", date(1990, 1, 1), ["baggage"])
            self.assertEqual(c["subtotal"], base + 9000)
        finally:                                                             # restore the default price
            conn.execute("UPDATE service_prices SET price_dom = 7000 WHERE service_key = 'baggage'")
            conn.commit()
            conn.close()

    def test_child_cannot_travel_without_an_adult(self):
        dom, intl = self.domestic_flight(), self.intl_flight()
        seat = lambda fl: self.f.free_seats(fl, "Economy")[0]
        # domestic: under 14 alone is forbidden, 16 alone is allowed
        ok, msg, _ = self.f.validate_passengers(
            dom, "Economy", [{"name": "Small Kid", "birth": born(10).isoformat(), "seat": seat(dom)}])
        self.assertFalse(ok)
        self.assertIn("under 14", msg)
        ok, _, _ = self.f.validate_passengers(
            dom, "Economy", [{"name": "Teen Kid", "birth": born(16).isoformat(), "seat": seat(dom)}])
        self.assertTrue(ok)
        # international: under 18 alone is forbidden
        ok, msg, _ = self.f.validate_passengers(
            intl, "Economy", [{"name": "Teen Kid", "birth": born(16).isoformat(), "seat": seat(intl)}])
        self.assertFalse(ok)
        self.assertIn("under 18", msg)


# =============== Unit tests of single patterns ===============
class PatternUnitTests(unittest.TestCase):
    def test_singleton_returns_same_object(self):
        self.assertIs(Database(), Database())

    def test_factory_returns_right_ticket_class(self):
        self.assertIsInstance(get_creator("Business").create_ticket(100), BusinessTicket)
        self.assertIsInstance(get_creator("Economy").create_ticket(100), EconomyTicket)
        self.assertEqual(get_creator("Business").create_ticket(100).get_price(), 100)

    def test_state_forbidden_transitions(self):
        with self.assertRaises(InvalidTransition):
            BookingContext("cancelled").pay()
        with self.assertRaises(InvalidTransition):
            FlightContext("departed").delay()
        self.assertEqual(BookingContext("created").pay(), "paid")

    def test_observer_attach_notify_detach(self):
        class Counter(Observer):
            def __init__(self):
                self.count = 0

            def update(self, event):
                self.count += 1

        pub, obs = EventPublisher(), Counter()
        pub.attach(obs)
        pub.notify(Event("test", "hello", [1]))
        pub.detach(obs)
        pub.notify(Event("test", "hello", [1]))
        self.assertEqual(obs.count, 1)


if __name__ == "__main__":
    unittest.main(buffer=True)