# Airline Booking System

**Project:** Airline booking web application demonstrating eight software design patterns (Creational, Structural, and Behavioral).

**Author:** Sholpan Mergenbayeva  
**Group:** SIS-2408CS  
**University:** International University of Information Technologies (IITU)  
**Year:** 2026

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
python -m unittest tests.test_scenarios -v -b
```

**Latest test results:** 28 tests passed, 0 failed.

The tests cover design patterns, authentication, flight search, pricing, booking operations, notifications, access control, and business rules.