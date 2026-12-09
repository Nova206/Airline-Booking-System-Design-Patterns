# Smart Airport Management System

Project: design patterns (Creational, Structural, Behavioral).

**Author:** Sholpan (group: SIS-2408CS)
**Year:** 2026

## About
Flask + SQLite + HTML/CSS web application: flight search between 15 cities,
booking for several passengers, price calculation, payment, e-ticket,
notifications about delays, admin panel. No JavaScript.

## Design patterns (8)
- Creational: Singleton, Factory Method, Builder
- Structural: Decorator, Facade
- Behavioral: Strategy, State, Observer

Description of every pattern: docs/patterns.md
UML diagram: docs/uml_diagram.svg

## How to run
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py

Open http://127.0.0.1:5000
Admin account: admin@airport.kz / admin123
The first start creates the database (about 30 seconds).

## Tests
python -m unittest tests.test_scenarios -v -b