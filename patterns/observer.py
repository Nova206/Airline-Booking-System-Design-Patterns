"""
PATTERN: OBSERVER (Behavioral)
EventPublisher (the Subject) keeps a list of observers.
When something happens (flight delayed, booking paid ...) the service creates an Event
and calls notify(). Every attached observer reacts in its own way:
 - NotificationObserver saves a notification for every affected user (database)
 - LogObserver prints the event to the terminal
New observers (e-mail, SMS) can be added without changing the flight or booking code.
"""
from abc import ABC, abstractmethod
from datetime import datetime

from patterns.singleton import Database


class Event:
    def __init__(self, kind, text, user_ids):
        self.kind = kind            # delay, cancel, depart, restore, booking, payment, refund
        self.text = text
        self.user_ids = list(user_ids)


class Observer(ABC):
    @abstractmethod
    def update(self, event):
        ...


class NotificationObserver(Observer):
    """Saves the event as a notification for every affected user."""

    def update(self, event):
        if not event.user_ids:
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = Database().connect()
        conn.executemany(
            "INSERT INTO notifications (user_id, text, kind, created_at) VALUES (?,?,?,?)",
            [(uid, event.text, event.kind, now) for uid in event.user_ids])
        conn.commit()
        conn.close()


class LogObserver(Observer):
    """Prints the event to the terminal."""

    def update(self, event):
        print(f"[EVENT:{event.kind}] {event.text} -> users {event.user_ids}")


class EventPublisher:
    """The Subject."""

    def __init__(self):
        self._observers = []

    def attach(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event):
        for observer in list(self._observers):
            observer.update(event)