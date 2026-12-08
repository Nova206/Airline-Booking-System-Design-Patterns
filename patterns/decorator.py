"""
PATTERN: DECORATOR (Structural)
A basic ticket is wrapped by service decorators (baggage, meal, priority boarding).
Each decorator adds its own cost and description line.
If the service is already included in the ticket class, it costs 0.
"""
from abc import ABC, abstractmethod


class TicketComponent(ABC):
    @abstractmethod
    def cost(self):
        ...

    @abstractmethod
    def lines(self):
        """List of (description, amount) for the receipt."""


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
    price_dom = 0
    price_intl = 0

    def __init__(self, component):
        self._component = component
        self.ticket = component.ticket
        self.is_international = component.is_international

    def own_cost(self):
        if self.key in self.ticket.included:
            return 0
        return self.price_intl if self.is_international else self.price_dom

    def cost(self):
        return self._component.cost() + self.own_cost()

    def lines(self):
        label = self.title + (" (included)" if self.key in self.ticket.included else "")
        return self._component.lines() + [(label, self.own_cost())]


class ExtraBaggage(ServiceDecorator):
    key, title = "baggage", "Checked baggage 23 kg"
    price_dom, price_intl = 7000, 15000


class Meal(ServiceDecorator):
    key, title = "meal", "In-flight meal"
    price_dom, price_intl = 3500, 3500


class PriorityBoarding(ServiceDecorator):
    key, title = "priority", "Priority boarding"
    price_dom, price_intl = 2500, 2500


SERVICE_CLASSES = {"baggage": ExtraBaggage, "meal": Meal, "priority": PriorityBoarding}


def apply_services(component, keys):
    """Wraps the component with the chosen decorators."""
    for key in dict.fromkeys(keys):          # remove duplicates, keep order
        cls = SERVICE_CLASSES.get(key)
        if cls:
            component = cls(component)
    return component


def service_catalog(ticket, is_international):
    """List of services for the UI with price and 'included' flag."""
    return [
        {"key": key, "title": cls.title,
         "price": cls.price_intl if is_international else cls.price_dom,
         "included": key in ticket.included}
        for key, cls in SERVICE_CLASSES.items()
    ]