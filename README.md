# Airline Booking System

**Project:** Airline booking web application demonstrating eight software design patterns (Creational, Structural, and Behavioral).

**Author:** Sholpan Mergenbayeva  
**Group:** SIS-2408CS  
**University:** International Information Technology University (IITU)  
**Year:** 2026

## EXAM Video Demonstration

A video demonstration of the Airline Booking System is available on YouTube.

**Watch the project demonstration:** https://youtu.be/nC5jSjaI-hE?si=7ttTyV1RqD8snQhN
The video demonstrates the main application features, booking workflow, pricing functionality, and implementation of the design patterns.

## About

A web-based airline booking system developed using Python, Flask, SQLite, HTML, and CSS. The application does not use JavaScript.

Main features:
- Flight search across 15 cities.
- Flight filtering and sorting.
- Booking flights for multiple passengers.
- Seat selection.
- Ticket price calculation and child discounts.
- Additional services and dynamic pricing.
- Booking payment and cancellation.
- Electronic tickets.
- Notifications about flight delays and cancellations.
- Administrator panel for managing flights and service prices.
- User authentication and access control.

## Design Patterns (8)

The project implements eight design patterns:

**Creational:**
- Singleton
- Factory Method
- Builder

**Structural:**
- Decorator
- Facade

**Behavioral:**
- Strategy
- State
- Observer

Detailed descriptions of all eight patterns: `docs/patterns.md`

UML class diagram: `docs/uml_diagram.svg`

## Technologies

- Python
- Flask
- SQLite
- HTML5
- CSS3
- SVG
- Python unittest framework

## How to Run

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
python app.py
```

Open the application in your browser:

http://127.0.0.1:5000

**Note:** The application initializes the database on the first startup.

## Administrator Account

- **Email:** `admin@airport.kz`
- **Password:** `admin123`

Use these credentials only in a local testing environment. Change the default password before any public deployment.

## Tests

Run the automated test suite:

```bash
python -m unittest tests.test_scenarios tests.test_refactoring -v -b
```

**Latest test results:** 36 tests passed, 0 failed (28 scenario tests and 8 refactoring tests).

The scenario tests (`tests/test_scenarios.py`) cover design patterns, authentication, flight search, pricing, booking operations, notifications, access control, and business rules.

The refactoring tests (`tests/test_refactoring.py`) verify the Open/Closed registries for ticket classes and services, dependency injection in `AirportFacade`, and the Liskov Substitution contracts of the `Ticket`, `TicketComponent`, `BookingState`, `FlightState` and `Observer` subclasses.
