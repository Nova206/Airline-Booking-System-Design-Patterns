
"""
PATTERN: DECORATOR (Structural)

A basic ticket is wrapped by service decorators.
Each decorator adds its own cost and description.
Service prices are loaded from the SQLite database.
Included services have zero additional cost.
"""

from abc import ABC, abstractmethod

from patterns.singleton import Database


class TicketComponent(ABC):
    @abstractmethod
    def cost(self):
        ...

    @abstractmethod
    def lines(self):
        """List of (description, amount) for the receipt."""
        ...


class BasicTicket(TicketComponent):
    """Concrete component: the fare itself."""

    def __init__(self, ticket, is_international):
        self.ticket = ticket
        self.is_international = is_international

    def cost(self):
        return self.ticket.get_price()

    def lines(self):
        return [(f"{self.ticket.label} fare", self.ticket.get_price())]


class ServiceDecorator(TicketComponent):
    key = ""
    title = ""

    def __init__(self, component):
        self._component = component
        self.ticket = component.ticket
        self.is_international = component.is_international

    def get_service_price(self):
        """Load the service price from SQLite."""
        conn = Database().connect()

        row = conn.execute(
            """
            SELECT price_dom, price_intl, is_active
            FROM service_prices
            WHERE service_key = ?
            """,
            (self.key,)
        ).fetchone()

        conn.close()

        if row is None or not row["is_active"]:
            return 0

        if self.is_international:
            return row["price_intl"]

        return row["price_dom"]

    def own_cost(self):
        if self.key in self.ticket.included:
            return 0

        return self.get_service_price()

    def cost(self):
        return self._component.cost() + self.own_cost()

    def lines(self):
        included = self.key in self.ticket.included
        label = self.title + (" (included)" if included else "")

        return self._component.lines() + [
            (label, self.own_cost())
        ]


class ExtraBaggage(ServiceDecorator):
    key = "baggage"
    title = "Checked baggage 23 kg"


class Meal(ServiceDecorator):
    key = "meal"
    title = "In-flight meal"


class PriorityBoarding(ServiceDecorator):
    key = "priority"
    title = "Priority boarding"

class TravelInsurance(ServiceDecorator):
    key = "insurance"
    title = "Travel insurance"

SERVICE_CLASSES = {}


def register_service(cls):
    """Class decorator: a new service registers itself (Open/Closed Principle)."""
    SERVICE_CLASSES[cls.key] = cls
    return cls


for _cls in (ExtraBaggage, Meal, PriorityBoarding, TravelInsurance):
    register_service(_cls)

def apply_services(component, keys):
    """Wraps the component with the chosen decorators."""

    for key in dict.fromkeys(keys):
        cls = SERVICE_CLASSES.get(key)

        if cls:
            component = cls(component)

    return component


def service_catalog(ticket, is_international):
    """Returns available services and their database prices."""

    result = []

    for key, cls in SERVICE_CLASSES.items():
        decorator = cls(
            BasicTicket(ticket, is_international)
        )

        result.append({
            "key": key,
            "title": cls.title,
            "price": decorator.get_service_price(),
            "included": key in ticket.included,
        })

    return result
