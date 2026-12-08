"""
PATTERN: STATE (Behavioral)
The behaviour of a booking / flight depends on its current state.
Every state is a class that knows which transitions are allowed.
Forbidden transitions raise InvalidTransition (for example: paying a cancelled booking).

Booking:  Created --pay--> Paid --cancel--> Cancelled
          Created --cancel--> Cancelled
Flight:   Scheduled <-> Delayed ; Scheduled/Delayed --> Departed / Cancelled (final)
"""
from abc import ABC


class InvalidTransition(Exception):
    pass


# ======================= Booking =======================
class BookingState(ABC):
    code = ""
    label = ""
    can_pay = False
    can_cancel = False

    def pay(self):
        raise InvalidTransition("This booking cannot be paid")

    def cancel(self):
        raise InvalidTransition("This booking cannot be cancelled")


class CreatedState(BookingState):
    code, label = "created", "Awaiting payment"
    can_pay = can_cancel = True

    def pay(self):
        return PaidState()

    def cancel(self):
        return CancelledState()


class PaidState(BookingState):
    code, label = "paid", "Paid"
    can_cancel = True

    def pay(self):
        raise InvalidTransition("The booking is already paid")

    def cancel(self):
        return CancelledState()


class CancelledState(BookingState):
    code, label = "cancelled", "Cancelled"

    def pay(self):
        raise InvalidTransition("The booking is cancelled and cannot be paid")

    def cancel(self):
        raise InvalidTransition("The booking is already cancelled")


BOOKING_STATES = {s.code: s for s in (CreatedState, PaidState, CancelledState)}


class BookingContext:
    def __init__(self, status):
        self.state = BOOKING_STATES[status]()

    @property
    def code(self):
        return self.state.code

    def pay(self):
        self.state = self.state.pay()
        return self.code

    def cancel(self):
        self.state = self.state.cancel()
        return self.code


# ======================= Flight =======================
class FlightState(ABC):
    code = ""
    label = ""
    actions = ()            # actions the admin may use in this state

    def delay(self):
        raise InvalidTransition("This flight cannot be delayed")

    def depart(self):
        raise InvalidTransition("This flight cannot depart")

    def cancel(self):
        raise InvalidTransition("This flight cannot be cancelled")

    def restore(self):
        raise InvalidTransition("Nothing to reset: the flight is not delayed")


class ScheduledState(FlightState):
    code, label = "scheduled", "Scheduled"
    actions = ("delay", "depart", "cancel")

    def delay(self):
        return DelayedState()

    def depart(self):
        return DepartedState()

    def cancel(self):
        return CancelledFlightState()


class DelayedState(FlightState):
    code, label = "delayed", "Delayed"
    actions = ("delay", "depart", "cancel", "restore")

    def delay(self):
        return DelayedState()           # can be delayed again

    def depart(self):
        return DepartedState()

    def cancel(self):
        return CancelledFlightState()

    def restore(self):
        return ScheduledState()


class DepartedState(FlightState):
    code, label = "departed", "Departed"          # final state

    def delay(self):
        raise InvalidTransition("The flight has already departed")

    def depart(self):
        raise InvalidTransition("The flight has already departed")

    def cancel(self):
        raise InvalidTransition("The flight has already departed")

    def restore(self):
        raise InvalidTransition("The flight has already departed")


class CancelledFlightState(FlightState):
    code, label = "cancelled", "Cancelled"        # final state

    def delay(self):
        raise InvalidTransition("The flight is cancelled")

    def depart(self):
        raise InvalidTransition("The flight is cancelled")

    def cancel(self):
        raise InvalidTransition("The flight is already cancelled")

    def restore(self):
        raise InvalidTransition("A cancelled flight cannot be restored")


FLIGHT_STATES = {s.code: s for s in (ScheduledState, DelayedState, DepartedState, CancelledFlightState)}


class FlightContext:
    def __init__(self, status):
        self.state = FLIGHT_STATES[status]()

    @property
    def code(self):
        return self.state.code

    @property
    def actions(self):
        return self.state.actions

    def delay(self):
        self.state = self.state.delay()
        return self.code

    def depart(self):
        self.state = self.state.depart()
        return self.code

    def cancel(self):
        self.state = self.state.cancel()
        return self.code

    def restore(self):
        self.state = self.state.restore()
        return self.code