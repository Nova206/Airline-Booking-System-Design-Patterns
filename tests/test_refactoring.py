"""Tests for the refactoring stage: OCP (registries), DIP (injection), LSP (contracts)."""
import os, sys, unittest, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from patterns.singleton import Database

_tmp = tempfile.mkdtemp()
def _setup(self):
    self.path = os.path.join(_tmp, "refactor.db"); self.create_tables()
Database._setup = _setup
Database._instance = None

from patterns import factory, decorator, state, observer
from patterns.factory import Ticket, register_creator, TicketCreator, get_creator
from patterns.decorator import (TicketComponent, BasicTicket, ServiceDecorator,
                                register_service, apply_services, SERVICE_CLASSES)
from patterns.facade import AirportFacade


def all_subclasses(cls):
    out = set()
    for c in cls.__subclasses__():
        out |= {c} | all_subclasses(c)
    return out


class OpenClosed(unittest.TestCase):
    def test_new_ticket_class_without_editing_factory(self):
        class PremiumTicket(Ticket):
            class_name, label = "Premium", "Premium"
        class PremiumCreator(TicketCreator):
            def create_ticket(self, base_price):
                return PremiumTicket(base_price)
        register_creator("Premium", PremiumCreator())
        t = get_creator("Premium").create_ticket(50000)
        self.assertEqual(t.get_price(), 50000)
        factory._CREATORS.pop("Premium")

    def test_new_service_without_editing_decorator_module(self):
        @register_service
        class Wifi(ServiceDecorator):
            key, title = "wifi", "Wi-Fi"
            def get_service_price(self):
                return 1500
        t = get_creator("Economy").create_ticket(40000)
        comp = apply_services(BasicTicket(t, False), ["wifi"])
        self.assertEqual(comp.cost(), 41500)
        SERVICE_CLASSES.pop("wifi")


class LiskovContracts(unittest.TestCase):
    def test_every_ticket_subclass_honours_the_contract(self):
        subs = all_subclasses(Ticket)
        self.assertGreaterEqual(len(subs), 4)
        for cls in subs:
            if cls.__module__ != "patterns.factory":
                continue
            t = cls(12345)
            self.assertEqual(t.get_price(), 12345, cls.__name__)
            self.assertTrue(t.class_name, cls.__name__)
            self.assertIsInstance(t.included, tuple)
            self.assertLess(t.zone[0], 20)

    def test_every_decorator_is_a_ticket_component(self):
        t = get_creator("Business").create_ticket(100000)
        base = BasicTicket(t, True)
        for key, cls in SERVICE_CLASSES.items():
            d = cls(base)
            self.assertIsInstance(d, TicketComponent)
            self.assertGreaterEqual(d.cost(), base.cost(), key)
            self.assertEqual(d.lines()[0][1], base.cost())

    def test_every_booking_state_substitutes_base_state(self):
        for cls in all_subclasses(state.BookingState):
            s = cls()
            for action in ("pay", "cancel"):
                try:
                    nxt = getattr(s, action)()
                    self.assertIsInstance(nxt, state.BookingState)
                except state.InvalidTransition:
                    pass                      # the only allowed failure type

    def test_every_flight_state_substitutes_base_state(self):
        for cls in all_subclasses(state.FlightState):
            s = cls()
            for action in ("delay", "depart", "cancel", "restore"):
                try:
                    self.assertIsInstance(getattr(s, action)(), state.FlightState)
                except state.InvalidTransition:
                    pass

    def test_every_observer_implements_update(self):
        for cls in all_subclasses(observer.Observer):
            self.assertTrue(callable(getattr(cls, "update")))


class DependencyInjection(unittest.TestCase):
    def test_facade_accepts_fake_services(self):
        calls = []
        class FakeAuth:
            def ensure_admin(self): calls.append("admin")
            def login(self, e, p): return True, "fake"
        class FakeAirport:
            def search_flights(self, **kw): return ["F1"]
        f = AirportFacade("static", auth=FakeAuth(), airport=FakeAirport(), seed=None)
        self.assertEqual(f.login("a", "b"), (True, "fake"))
        self.assertEqual(f.search_flights(origin="X"), ["F1"])
        self.assertEqual(calls, ["admin"])


if __name__ == "__main__":
    unittest.main()