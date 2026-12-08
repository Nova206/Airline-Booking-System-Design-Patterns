"""
PATTERN: STRATEGY (Behavioral)
The discount rule is a separate interchangeable object:
 - domestic flight, age under 18  -> 40%
 - international flight, age under 12 -> 20%
 - otherwise no discount
The discount is calculated from the TOTAL cost (fare + services).
"""
from abc import ABC, abstractmethod


class DiscountStrategy(ABC):
    name = ""
    percent = 0

    def discount_amount(self, total):
        return round(total * self.percent / 100)


class NoDiscount(DiscountStrategy):
    name, percent = "No discount", 0


class DomesticChildDiscount(DiscountStrategy):
    name, percent = "Domestic child discount (under 18)", 40


class InternationalChildDiscount(DiscountStrategy):
    name, percent = "International child discount (under 12)", 20


def calculate_age(birth, on_date):
    return on_date.year - birth.year - ((on_date.month, on_date.day) < (birth.month, birth.day))


def choose_strategy(birth, flight_date, is_international) -> DiscountStrategy:
    """Context logic: picks the strategy automatically from the age on the departure date."""
    age = calculate_age(birth, flight_date)
    if is_international:
        return InternationalChildDiscount() if age < 12 else NoDiscount()
    return DomesticChildDiscount() if age < 18 else NoDiscount()