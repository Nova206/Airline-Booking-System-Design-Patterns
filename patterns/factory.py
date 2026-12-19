"""
PATTERN: FACTORY METHOD (Creational)
Each ticket class (Economy, Comfort, Business, First) has its own Creator.
The code asks for a creator by class name and gets a ready Ticket object
with its own seat zone and included services.
"""
from abc import ABC, abstractmethod


class Ticket(ABC):
    class_name = ""
    label = ""
    perks = ""
    included = ()        # services already included in the fare
    zone = (1, None)     # seat rows of this class (first row, last row)

    def __init__(self, base_price):
        self.base_price = base_price

    def get_price(self):
        return self.base_price


class EconomyTicket(Ticket):
    class_name, label = "Economy", "Economy"
    perks = "Standard seat"
    included = ()
    zone = (15, None)


class ComfortTicket(Ticket):
    class_name, label = "Comfort", "Comfort"
    perks = "Extra legroom, checked baggage included"
    included = ("baggage",)
    zone = (9, 14)


class BusinessTicket(Ticket):
    class_name, label = "Business", "Business"
    perks = "Wide seat, baggage, meal and priority boarding included"
    included = ("baggage", "meal", "priority")
    zone = (3, 8)


class FirstClassTicket(Ticket):
    class_name, label = "First", "First"
    perks = "Private suite, all services included"
    included = ("baggage", "meal", "priority")
    zone = (1, 2)


class TicketCreator(ABC):
    """Creator: declares the factory method."""

    @abstractmethod
    def create_ticket(self, base_price) -> Ticket:
        ...


class EconomyCreator(TicketCreator):
    def create_ticket(self, base_price):
        return EconomyTicket(base_price)


class ComfortCreator(TicketCreator):
    def create_ticket(self, base_price):
        return ComfortTicket(base_price)


class BusinessCreator(TicketCreator):
    def create_ticket(self, base_price):
        return BusinessTicket(base_price)


class FirstClassCreator(TicketCreator):
    def create_ticket(self, base_price):
        return FirstClassTicket(base_price)


_CREATORS = {}


def register_creator(class_name, creator):
    """New ticket classes are added by registration, existing code is not edited."""
    _CREATORS[class_name] = creator


register_creator("Economy", EconomyCreator())
register_creator("Comfort", ComfortCreator())
register_creator("Business", BusinessCreator())
register_creator("First", FirstClassCreator())


def get_creator(class_name) -> TicketCreator:
    return _CREATORS[class_name]