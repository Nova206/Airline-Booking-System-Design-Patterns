"""
PATTERN: FACADE (Structural)
AirportFacade gives app.py one simple interface to the whole subsystem:
AuthService, AirportService (and through it Factory, Decorator, Strategy, Builder,
State, Observer, Singleton). The web layer does not know about those classes.
"""
from services.auth_service import AuthService
from services.airport_service import AirportService
from seed_data import seed_flights


class AirportFacade:
    def __init__(self, static_folder, auth=None, airport=None, seed=seed_flights):
        # Dependencies are injected; defaults keep the old behaviour (Dependency Inversion)
        self._auth = auth or AuthService()
        self._airport = airport or AirportService(static_folder)
        self._auth.ensure_admin()
        if seed:
            seed()                          # fills flights only if the table is empty               # fills flights only if the table is empty

    # ---------- accounts ----------
    def register(self, name, email, password):
        return self._auth.register(name, email, password)

    def login(self, email, password):
        return self._auth.login(email, password)

    def dashboard_data(self, user_id):
        return {
            "user": self._auth.get_user(user_id),
            "stats": self._auth.get_dashboard_stats(user_id),
            "notes": self._airport.get_notifications(user_id, limit=3),
        }
    def user_exists(self, user_id):
        return self._auth.get_user(user_id) is not None
    
    # ---------- flights ----------
    def logo_path(self, airline):
        return self._airport.logo_path(airline)

    def filter_options(self):
        return self._airport.get_filter_options()

    def search_flights(self, **filters):
        return self._airport.search_flights(**filters)

    def get_flight(self, flight_id):
        return self._airport.get_flight(flight_id)

    # ---------- booking ----------
    def booking_options(self, flight):
        return self._airport.class_info(flight)
    def all_seats(self, flight, class_name):
        return self._airport.all_seats(flight, class_name)
    
    def free_seats(self, flight, class_name):
        return self._airport.free_seats(flight, class_name)

    def validate_passengers(self, flight, class_name, raw):
        return self._airport.validate_passengers(
            flight, class_name, raw)
    def calculate_price(self, flight, class_name, birth_date, service_keys):
        return self._airport.calculate_price(flight, class_name, birth_date, service_keys)

    def build_receipt(self, flight, draft):
        return self._airport.build_receipt(flight, draft)

    def checkout(self, user_id, flight, draft):
        return self._airport.create_booking(user_id, flight, draft)

    # ---------- my tickets ----------
    def user_bookings(self, user_id):
        return self._airport.list_user_bookings(user_id)

    def pay_booking(self, booking_id, user_id):
        return self._airport.pay_booking(booking_id, user_id)

    def cancel_booking(self, booking_id, user_id):
        return self._airport.cancel_booking(booking_id, user_id)

    def get_ticket(self, ticket_id, user_id):
        return self._airport.get_ticket(ticket_id, user_id)

    # ---------- notifications ----------
    def notifications(self, user_id, limit=None):
        return self._airport.get_notifications(user_id, limit)

    def unread_count(self, user_id):
        return self._airport.unread_count(user_id)

    def mark_read(self, user_id, notification_id=None):
        self._airport.mark_read(user_id, notification_id)

    # ---------- admin ----------
    def admin_flights(self, date=""):
        return self._airport.list_admin_flights(date)

    def set_flight_status(self, flight_id, action, minutes=0):
        return self._airport.set_status(flight_id, action, minutes)

    def add_flight(self, form):
        return self._airport.add_flight(form)