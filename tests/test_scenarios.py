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
from datetime import date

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
TEST_DAY = "2026-12-10"


def setUpModule():
    global FACADE
    FACADE = AirportFacade(os.path.join(ROOT, "static"))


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
    def test_real_price_from_aviasales_data(self):
        r = self.f.search_flights(origin="Almaty", destination="Beijing", date="2026-12-09",
                                  airline="China Southern", class_name="Economy")
        self.assertIn(138023, [x["price"] for x in r])      # the real Aviasales flight is still there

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
        child = self.f.calculate_price(fl, "Economy", date(2012, 5, 1), [])
        self.assertEqual(child["percent"], 40)
        self.assertEqual(child["total"], base - round(base * 40 / 100))

    def test_international_child_discount_and_age_borders(self):
        fl = self.intl_flight()
        base = self.price(fl, "Economy")
        c8 = self.f.calculate_price(fl, "Economy", date(2018, 5, 1), [])
        self.assertEqual(c8["percent"], 20)
        self.assertEqual(c8["total"], base - round(base * 20 / 100))
        self.assertEqual(self.f.calculate_price(fl, "Economy", date(2012, 5, 1), [])["percent"], 0)
        self.assertEqual(self.f.calculate_price(fl, "Economy", date(2014, 12, 10), [])["percent"], 0)   # exactly 12
        self.assertEqual(self.f.calculate_price(fl, "Economy", date(2014, 12, 11), [])["percent"], 20)  # 11 years
        dom = self.domestic_flight()
        self.assertEqual(self.f.calculate_price(dom, "Economy", date(2009, 12, 11), [])["percent"], 40)  # 17 years
        self.assertEqual(self.f.calculate_price(dom, "Economy", date(2008, 12, 10), [])["percent"], 0)   # exactly 18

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
        c = self.f.calculate_price(dom, "Economy", date(2012, 5, 1), ["baggage"])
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
        d = self.draft(fl, "Economy", [("Dad Dadov", "1985-04-02"), ("Kid Dadov", "2014-06-15")],
                       services={"0": ["baggage"]})
        ok, msg, bid = self.f.checkout(uid, fl, d)
        self.assertTrue(ok, msg)

        b = self.f.user_bookings(uid)[0]
        self.assertEqual(b["status"], "created")
        self.assertEqual(len(b["tickets"]), 2)
        expected = (self.f.calculate_price(fl, "Economy", date(1985, 4, 2), ["baggage"])["total"]
                    + self.f.calculate_price(fl, "Economy", date(2014, 6, 15), [])["total"])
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
        self.assertIn("taken", msg)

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