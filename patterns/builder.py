"""
PATTERN: BUILDER (Creational)
A booking is assembled step by step: user -> flight -> class -> passengers (with services).
The Director knows the order of the steps, the Builder knows how to make each part.
build() checks that the booking is complete and returns the finished Booking object.
"""
from datetime import date


class Booking:
    """The product that the Builder creates."""

    def __init__(self):
        self.user_id = None
        self.flight = None
        self.class_name = None
        self.passengers = []        # dicts: name, birth, seat, services, calc

    @property
    def count(self):
        return len(self.passengers)

    @property
    def total_price(self):
        return sum(p["calc"]["total"] for p in self.passengers)

    @property
    def total_discount(self):
        return sum(p["calc"]["discount"] for p in self.passengers)


class BookingBuilder:
    def __init__(self, price_calculator):
        # price_calculator(flight, class_name, birth_date, service_keys) -> dict
        # (it uses Factory + Decorator + Strategy)
        self._calculate = price_calculator
        self.reset()

    def reset(self):
        self._booking = Booking()
        return self

    def set_user(self, user_id):
        self._booking.user_id = user_id
        return self

    def set_flight(self, flight):
        self._booking.flight = flight
        return self

    def set_class(self, class_name):
        self._booking.class_name = class_name
        return self

    def add_passenger(self, name, birth, seat, services):
        b = self._booking
        if b.flight is None or b.class_name is None:
            raise ValueError("Set the flight and the class before adding passengers")
        calc = self._calculate(b.flight, b.class_name, date.fromisoformat(birth), services)
        b.passengers.append({"name": name, "birth": birth, "seat": seat,
                             "services": list(services), "calc": calc})
        return self

    def build(self):
        b = self._booking
        if b.user_id is None or b.flight is None or b.class_name is None:
            raise ValueError("Booking is incomplete")
        if not b.passengers:
            raise ValueError("Booking needs at least one passenger")
        self.reset()                # the builder can be used again
        return b


class BookingDirector:
    """Knows the correct order of the building steps."""

    def __init__(self, builder):
        self.builder = builder

    def construct(self, user_id, flight, draft):
        self.builder.set_user(user_id).set_flight(flight).set_class(draft["class_name"])
        for i, p in enumerate(draft["passengers"]):
            self.builder.add_passenger(p["name"], p["birth"], p["seat"],
                                       draft["services"].get(str(i), []))
        return self.builder.build()