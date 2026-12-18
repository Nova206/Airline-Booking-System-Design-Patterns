# Airline Booking System: Design Patterns

**Project:** Airline Booking System (Flask + SQLite + HTML/CSS + SVG, without JavaScript).

The project implements eight software design patterns divided into three categories:

- **Creational:** Singleton, Factory Method, Builder.
- **Structural:** Decorator, Facade.
- **Behavioral:** Strategy, State, Observer.

## 1. Singleton (Creational) — `patterns/singleton.py`

**Problem:** Different parts of the application need consistent access to the database. Creating multiple independent database manager objects could lead to unnecessary duplication and inconsistent database management.

**Solution:** The `Database` class implements the Singleton pattern through the `__new__()` method. It returns the same instance whenever `Database()` is called. This instance is used by components such as `AuthService`, `AirportService`, and `NotificationObserver`.

The class manages database initialization, table creation, and SQLite connection access.

## 2. Factory Method (Creational) — `patterns/factory.py`

**Problem:** The application supports different ticket classes: Economy, Comfort, Business, and First Class. Each class has its own properties and included services. Creating ticket objects directly throughout the application would make the code harder to maintain.

**Solution:** The Factory Method pattern provides an abstract `TicketCreator.create_ticket(price)` method. Concrete creators return ticket objects of the appropriate class.

The `get_creator()` function selects the corresponding creator based on the requested ticket class. This approach centralizes ticket creation and makes the system easier to extend.

## 3. Builder (Creational) — `patterns/builder.py`

**Problem:** A booking contains several related elements, including the user, flight, ticket class, passengers, additional services, and calculated prices. Constructing the booking in one operation would make the process less flexible.

**Solution:** The `BookingBuilder` constructs a booking step by step using methods such as `set_user()`, `set_flight()`, `set_class()`, and `add_passenger()`.

The `build()` method validates the required information and creates the final `Booking` object. The `BookingDirector.construct()` method coordinates the construction sequence, while `reset()` allows the builder to be reused.

This pattern separates the construction of a booking from the business logic that uses it.

## 4. Decorator (Structural) — `patterns/decorator.py`

**Problem:** Passengers can select additional services, such as extra baggage, meals, and priority boarding. These services can be combined, and each one may affect the final ticket price.

**Solution:** The Decorator pattern adds services dynamically without modifying the original ticket class.

`BasicTicket` represents the basic ticket, while decorators such as `ExtraBaggage`, `Meal`, and `PriorityBoarding` add additional functionality. Each decorator updates the total cost and adds information to the ticket receipt.

If a service is already included in the selected ticket class, its additional cost is zero.

## 5. Facade (Structural) — `patterns/facade.py`

**Problem:** The Flask routes should not directly manage all internal services and design patterns. Direct interaction with multiple subsystems would increase dependencies and make the application harder to maintain.

**Solution:** The `AirportFacade` provides a simplified interface to the main application functionality.

It includes methods such as `login()`, `search_flights()`, `checkout()`, and `set_flight_status()`. The main business operations in `app.py` are handled through the facade, while some presentation and helper functions are imported separately.

This approach reduces the coupling between the web layer and the internal subsystems.

## 6. Strategy (Behavioral) — `patterns/strategy.py`

**Problem:** Passenger discounts depend on the passenger's age and whether the flight is domestic or international. Using multiple conditional statements throughout the application would make discount calculations difficult to maintain.

**Solution:** The Strategy pattern encapsulates discount rules in separate classes.

The project uses `DiscountStrategy`, `NoDiscount`, `DomesticChildDiscount`, and `InternationalChildDiscount`.

The `choose_strategy()` function selects the appropriate discount strategy according to the passenger's age on the departure date and the flight type.

The implemented rules include a 40% discount for eligible children on domestic flights and a 20% discount for eligible children on international flights. The discount is calculated from the total cost, including the fare and additional services.

## 7. State (Behavioral) — `patterns/state.py`

**Problem:** Available operations depend on the current status of a booking or flight. Without explicit state management, invalid status changes could occur.

**Solution:** The State pattern represents different booking and flight statuses using separate state classes.

Booking lifecycle:

`Created → Paid → Cancelled`

Flight lifecycle includes `Scheduled`, `Delayed`, `Departed`, and `Cancelled` states. The state classes control which transitions are allowed.

Invalid transitions raise `InvalidTransition`. For example, a cancelled booking cannot be paid, and a departed flight cannot be delayed.

The administrative interface also provides actions according to the current flight state.

## 8. Observer (Behavioral) — `patterns/observer.py`

**Problem:** Important events, such as flight delays, cancellations, and payment changes, must generate notifications. The main business logic should not depend directly on how notifications are stored or displayed.

**Solution:** The Observer pattern uses `EventPublisher` to manage registered observers.

When an event occurs, the publisher sends an `Event` to its observers. `NotificationObserver` stores notifications in the SQLite `notifications` table, while `LogObserver` outputs event information to the terminal.

The publisher supports attaching and detaching observers. This structure provides a basis for extending the notification system with additional delivery methods in the future.

## How the Patterns Work Together

The eight patterns cooperate to support the main booking and flight-management processes:

1. **Singleton** provides a shared database manager instance for the application components.
2. **Builder** collects the information required to construct a booking.
3. **Factory Method** creates the appropriate ticket object according to the selected class.
4. **Decorator** adds optional services and updates the ticket cost.
5. **Strategy** applies the appropriate passenger discount.
6. **State** controls valid booking and flight status transitions.
7. **Observer** processes important events and stores passenger notifications.
8. **Facade** provides a simplified interface through which the Flask application accesses the main business operations.

For example, when a passenger books a ticket, the system constructs the booking, creates the selected ticket type, applies additional services and discount rules, and saves the result. During the booking lifecycle, the State pattern controls status changes, while the Observer pattern handles relevant events.

When an administrator changes a flight status, the system checks whether the transition is valid. Flight cancellation also triggers the corresponding booking cancellation and notification processes.

The Singleton pattern supports shared database management throughout these operations, while the Facade reduces the complexity of interaction between the web layer and internal services.

                 Flask Application (app.py)
                            |
                            v
                   AirportFacade
                            |
                            v
                    AirportService
                            |
          +-----------------+-----------------+
          |                 |                 |
          v                 v                 v
       Builder            State            Observer
          |
          v
       Factory
          |
          v
       Decorator
          |
          v
       Strategy
          |
          v
    Singleton Database
    
    Figure 1. Simplified interaction of the eight design patterns in the Airline Booking System. **