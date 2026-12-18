from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash # type: ignore

from patterns.facade import AirportFacade
from services.airport_service import money, status_label, class_label, booking_status_label, departure_is_future
from patterns.singleton import Database
app = Flask(__name__)
app.secret_key = "airport-secret-key-change-me"

facade = AirportFacade(app.static_folder)       # Facade: the only entry point to the logic

app.jinja_env.filters["money"] = money
app.jinja_env.filters["status_label"] = status_label
app.jinja_env.filters["class_label"] = class_label
app.jinja_env.filters["booking_status_label"] = booking_status_label
app.jinja_env.globals["logo_url"] = lambda airline: url_for("static", filename=facade.logo_path(airline))


@app.context_processor
def inject_unread():
    """The number of unread notifications is available in every template (menu badge)."""
    uid = session.get("user_id")
    return {"unread_count": facade.unread_count(uid) if uid else 0}


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first", "error")
            return redirect(url_for("login"))
        if not facade.user_exists(session["user_id"]):      # the database was recreated
            session.clear()
            flash("Your session expired. Please log in again.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first", "error")
            return redirect(url_for("login"))
        if not facade.user_exists(session["user_id"]):
            session.clear()
            flash("Your session expired. Please log in again.", "error")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("This page is for administrators only", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        ok, message = facade.register(request.form["name"], request.form["email"], request.form["password"])
        flash(message, "success" if ok else "error")
        if ok:
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = facade.login(request.form["email"], request.form["password"])
        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("Wrong email or password", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out", "success")
    return redirect(url_for("login"))

@app.route("/toggle-theme", methods=["POST"])
@login_required
def toggle_theme():
    current_theme = session.get("theme", "default")

    if current_theme == "christmas":
        session["theme"] = "default"
    else:
        session["theme"] = "christmas"

    return redirect(request.referrer or url_for("dashboard"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", **facade.dashboard_data(session["user_id"]))


# ---------------- Flights ----------------
@app.route("/flights")
@login_required
def flights():
    options = facade.filter_options()
    f = {
        "origin": request.args.get("origin", "Almaty"),
        "destination": request.args.get("destination", ""),
        "date": request.args.get("date") or options["min_date"],
        "kind": request.args.get("kind", ""),
        "airline": request.args.get("airline", ""),
        "class_name": request.args.get("class_name", ""),
        "airport": request.args.get("airport", ""),
        "direct": request.args.get("direct") == "1",
        "sort": request.args.get("sort", "departure"),
    }
    results = facade.search_flights(
        origin=f["origin"], destination=f["destination"], date=f["date"], kind=f["kind"],
        airline=f["airline"], class_name=f["class_name"], direct_only=f["direct"],
        airport=f["airport"], sort=f["sort"],
    )
    total = len(results)
    results = results[:150]
    return render_template("flights.html", flights=results, total=total, options=options, f=f)


# ---------------- Booking ----------------
def get_bookable_flight(flight_id):
    fl = facade.get_flight(flight_id)

    if not fl:
        flash("Flight not found", "error")
        return None

    if fl["status"] in ("departed", "cancelled") or not departure_is_future(fl["departure"]):
        flash(
            "This flight has already departed or its departure time has passed. Booking is unavailable.",
            "error"
        )
        return None

    return fl


def get_draft(flight_id):
    draft = session.get("draft")
    return draft if draft and draft["flight_id"] == flight_id else None


@app.route("/book/<int:flight_id>", methods=["GET", "POST"])
@login_required
def book_step1(flight_id):
    fl = get_bookable_flight(flight_id)
    if not fl:
        return redirect(url_for("flights"))
    perks, free = facade.booking_options(fl)
    draft = get_draft(flight_id)

    if request.method == "POST":
        class_name = request.form.get("class_name", "")
        try:
            count = int(request.form.get("count", 1))
        except ValueError:
            count = 0
        if class_name not in free:
            flash("Choose a class", "error")
        elif not 1 <= count <= 9:
            flash("Number of passengers must be from 1 to 9", "error")
        elif count > free[class_name]:
            flash(f"Only {free[class_name]} seats left in this class", "error")
        else:
            session["draft"] = {"flight_id": flight_id, "class_name": class_name,
                                "count": count, "passengers": [], "services": {}}
            return redirect(url_for("book_step2", flight_id=flight_id))
    return render_template("booking_step1.html", fl=fl, perks=perks, free=free, draft=draft)


@app.route("/book/<int:flight_id>/passengers", methods=["GET", "POST"])
@login_required
def book_step2(flight_id):
    fl = get_bookable_flight(flight_id)
    draft = get_draft(flight_id)
    if not fl:
        return redirect(url_for("flights"))
    if not draft:
        return redirect(url_for("book_step1", flight_id=flight_id))

    passengers = draft["passengers"]
    if request.method == "POST":
        raw = [{"name": request.form.get(f"name_{i}", ""), "birth": request.form.get(f"birth_{i}", ""),
                "seat": request.form.get(f"seat_{i}", "")} for i in range(draft["count"])]
        ok, message, cleaned = facade.validate_passengers(fl, draft["class_name"], raw)
        if ok:
            draft["passengers"] = cleaned
            draft["services"] = {}
            session["draft"] = draft
            return redirect(url_for("book_step3", flight_id=flight_id))
        flash(message, "error")
        passengers = cleaned

    return render_template(
         "booking_step2.html",
        fl=fl,
        draft=draft,
        passengers=passengers,
        seats=facade.free_seats(fl, draft["class_name"]),
        all_seats=facade.all_seats(fl, draft["class_name"])
)


@app.route("/book/<int:flight_id>/services", methods=["GET", "POST"])
@login_required
def book_step3(flight_id):
    fl = get_bookable_flight(flight_id)
    draft = get_draft(flight_id)

    if not fl:
        return redirect(url_for("flights"))

    if not draft:
        return redirect(url_for("book_step1", flight_id=flight_id))

    if not draft["passengers"]:
        return redirect(url_for("book_step2", flight_id=flight_id))

    if request.method == "POST":
        draft["services"] = {
            str(i): request.form.getlist(f"svc_{i}")
            for i in range(draft["count"])
        }

        session["draft"] = draft

        # Continue to the mandatory passenger rules page
        if request.form.get("action") == "continue":
            return redirect(url_for("book_terms", flight_id=flight_id))

    receipt = facade.build_receipt(fl, draft)

    return render_template(
        "booking_step3.html",
        fl=fl,
        draft=draft,
        receipt=receipt
    )


@app.route("/book/<int:flight_id>/terms", methods=["GET", "POST"])
@login_required
def book_terms(flight_id):
    fl = get_bookable_flight(flight_id)
    draft = get_draft(flight_id)

    if not fl:
        return redirect(url_for("flights"))

    if not draft:
        return redirect(url_for("book_step1", flight_id=flight_id))

    if not draft["passengers"]:
        return redirect(url_for("book_step2", flight_id=flight_id))

    if request.method == "POST":

        # Server-side mandatory agreement validation
        if request.form.get("terms_accepted") != "yes":
            flash(
                "You must accept the Passenger Rules before continuing.",
                "error"
            )
            return render_template(
                "terms.html",
                fl=fl,
                draft=draft
            )

        # Create booking only after agreement is accepted
        ok, message, booking_id = facade.checkout(
            session["user_id"],
            fl,
            draft
        )

        if ok:
            session.pop("draft", None)
            flash(message, "success")
            return redirect(url_for("my_tickets"))

        flash(message, "error")
        return redirect(
            url_for("book_step2", flight_id=flight_id)
        )

    return render_template(
        "terms.html",
        fl=fl,
        draft=draft
    )


# ---------------- My tickets ----------------
@app.route("/my-tickets")
@login_required
def my_tickets():
    return render_template("my_tickets.html", bookings=facade.user_bookings(session["user_id"]))


@app.route("/booking/<int:booking_id>/pay", methods=["POST"])
@login_required
def pay_booking(booking_id):
    ok, message = facade.pay_booking(booking_id, session["user_id"])
    flash(message, "success" if ok else "error")
    return redirect(url_for("my_tickets"))


@app.route("/booking/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    ok, message = facade.cancel_booking(booking_id, session["user_id"])
    flash(message, "success" if ok else "error")
    return redirect(url_for("my_tickets"))


@app.route("/ticket/<int:ticket_id>")
@login_required
def view_ticket(ticket_id):
    data = facade.get_ticket(ticket_id, session["user_id"])
    if not data:
        flash("Ticket not found", "error")
        return redirect(url_for("my_tickets"))
    return render_template("ticket.html", **data)


# ---------------- Notifications ----------------
@app.route("/notifications")
@login_required
def notifications():
    return render_template("notifications.html", notes=facade.notifications(session["user_id"]))


@app.route("/notifications/read", methods=["POST"])
@login_required
def notifications_read_all():
    facade.mark_read(session["user_id"])
    flash("All notifications marked as read", "success")
    return redirect(url_for("notifications"))


@app.route("/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def notification_read(notification_id):
    facade.mark_read(session["user_id"], notification_id)
    return redirect(url_for("notifications"))


# ---------------- Admin ----------------
@app.route("/admin/flights")
@admin_required
def admin_flights():
    options = facade.filter_options()
    day = request.args.get("date") or options["min_date"]
    return render_template("admin_flights.html", flights=facade.admin_flights(day), date=day, options=options)


@app.route("/admin/flights/<int:flight_id>/status", methods=["POST"])
@admin_required
def admin_flight_status(flight_id):
    try:
        minutes = int(request.form.get("minutes", 0))
    except ValueError:
        minutes = 0
    ok, message = facade.set_flight_status(flight_id, request.form.get("action", ""), minutes)
    flash(message, "success" if ok else "error")
    return redirect(url_for("admin_flights", date=request.form.get("date", "")))


@app.route("/admin/flights/new", methods=["GET", "POST"])
@admin_required
def admin_add_flight():
    options = facade.filter_options()
    if request.method == "POST":
        ok, message = facade.add_flight(request.form)
        flash(message, "success" if ok else "error")
        if ok:
            return redirect(url_for("admin_flights", date=request.form.get("date", "")))
    return render_template("admin_add_flight.html", options=options)

@app.route("/admin/service-prices", methods=["GET", "POST"])
@admin_required
def admin_service_prices():
    db = Database()

    if request.method == "POST":
        conn = db.connect()

        try:
            services = conn.execute(
                "SELECT service_key FROM service_prices"
            ).fetchall()

            for service in services:
                key = service["service_key"]

                price_dom = int(request.form.get(f"{key}_dom", -1))
                price_intl = int(request.form.get(f"{key}_intl", -1))

                if price_dom < 0 or price_intl < 0:
                    raise ValueError("Prices cannot be negative.")

                conn.execute(
                    """
                    UPDATE service_prices
                    SET price_dom = ?, price_intl = ?
                    WHERE service_key = ?
                    """,
                    (price_dom, price_intl, key)
                )

            conn.commit()
            flash("Service prices updated successfully.", "success")

        except (ValueError, TypeError):
            conn.rollback()
            flash("Please enter valid non-negative prices.", "error")

        finally:
            conn.close()

        return redirect(url_for("admin_service_prices"))

    conn = db.connect()

    services = conn.execute(
        "SELECT * FROM service_prices ORDER BY id"
    ).fetchall()

    conn.close()

    return render_template(
        "admin_service_prices.html",
        services=services
    )
if __name__ == "__main__":
    app.run(debug=True)