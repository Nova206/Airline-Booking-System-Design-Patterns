# Smart Airport: design patterns

Project: Smart Airport Management System (Flask + SQLite + HTML/CSS, no JavaScript).
Eight patterns: Creational (Singleton, Factory Method, Builder), Structural (Decorator, Facade),
Behavioral (Strategy, State, Observer).
Note: Creational = Singleton, Factory Method, Builder; Structural = Decorator, Facade;
Behavioral = Strategy, State, Observer.

## 1. Singleton (Creational) - `patterns/singleton.py`
**Problem:** all parts of the application must use one database, not many separate objects.
**Solution:** class `Database` creates its only instance in `__new__` and returns it every time.
`Database()` called in `AuthService`, `AirportService` and `NotificationObserver` is always the same object.
It creates the tables and opens SQLite connections.

## 2. Factory Method (Creational) - `patterns/factory.py`
**Problem:** every ticket class (Economy, Comfort, Business, First) has its own seat zone, perks and
included services. The code must not contain a long `if class_name == ...` chain.
**Solution:** abstract `TicketCreator.create_ticket(price)`; each `...Creator` returns its own `...Ticket`.
`get_creator("Business")` gives the right creator. Used for seat zones, class descriptions and price calculation.

## 3. Builder (Creational) - `patterns/builder.py`
**Problem:** a booking has many parts (user, flight, class, several passengers, services, prices).
**Solution:** `BookingBuilder` adds the parts step by step (`set_user`, `set_flight`, `set_class`,
`add_passenger`), `build()` checks that the booking is complete and returns a `Booking`.
`BookingDirector.construct()` knows the right order. The builder is reusable (`reset()`).
It matches the three-step booking pages of the site.

## 4. Decorator (Structural) - `patterns/decorator.py`
**Problem:** services (baggage, meal, priority boarding) can be combined in any way and each changes the price.
**Solution:** `BasicTicket` is wrapped by `ExtraBaggage`, `Meal`, `PriorityBoarding`. Every wrapper adds its
cost and a receipt line. If the ticket class already includes the service, the wrapper adds 0.

## 5. Facade (Structural) - `patterns/facade.py`
**Problem:** the web layer would have to know AuthService, AirportService and all patterns inside.
**Solution:** `AirportFacade` has simple methods (`login`, `search_flights`, `checkout`, `set_flight_status` ...).
`app.py` imports only the facade. The subsystem can change without changing the routes.

## 6. Strategy (Behavioral) - `patterns/strategy.py`
**Problem:** the discount rule depends on the flight type and the passenger age.
**Solution:** `DiscountStrategy` with `NoDiscount`, `DomesticChildDiscount` (under 18, 40%) and
`InternationalChildDiscount` (under 12, 20%). `choose_strategy()` picks the strategy from the age on the
departure date. The discount is taken from the total cost (fare + services).

## 7. State (Behavioral) - `patterns/state.py`
**Problem:** what can be done with a booking or a flight depends on its status.
**Solution:** every status is a class. Booking: Created -> Paid -> Cancelled. Flight: Scheduled <-> Delayed,
then Departed or Cancelled (final). Forbidden transitions raise `InvalidTransition` (for example, paying a
cancelled booking, delaying a departed flight). The admin page shows only the buttons allowed by the state.

## 8. Observer (Behavioral) - `patterns/observer.py`
**Problem:** passengers must be informed about delays, cancellations, payments, but flights and bookings
should not know how a notification is stored.
**Solution:** `EventPublisher` keeps observers. The service publishes an `Event`; `NotificationObserver`
saves it in the table `notifications`, `LogObserver` prints it to the terminal. A new observer (e-mail, SMS)
is added with `attach()` without changing other code.

## How the patterns work together

1. **Singleton** gives one database to every other part.
2. The passenger opens the booking pages. **Builder** collects the booking. For every passenger it calls
   the price calculation: **Factory Method** creates the ticket of the chosen class, **Decorator** adds
   the services, **Strategy** subtracts the child discount.
3. The booking is saved. **State** controls its life cycle (Created -> Paid -> Cancelled).
4. Every important change is published as an event. **Observer** saves notifications for the right users.
5. When the admin changes a flight, **State** (flight) checks that the change is allowed. If the flight is
   cancelled, all its bookings are cancelled through the booking **State**, and **Observer** informs passengers.
6. **Facade** hides all of this: `app.py` calls only `AirportFacade`.

```
Facade -> AirportService -> Builder -> (Factory -> Decorator -> Strategy)
                         -> State (booking, flight) -> Observer -> notifications
                         -> Singleton Database
```