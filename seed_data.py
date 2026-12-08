"""
Seed data: Almaty -> Astana, Beijing, Seoul, Tokyo, Istanbul, Shanghai and Astana -> Almaty.
Real data (schedule and prices for 8-9 December) comes from Aviasales, except Shanghai
(its prices and times are APPROXIMATE). Prices for other days are MODELED by day_price().
"""
import re
from datetime import date, timedelta
from patterns.singleton import Database

CITIES = {
    "Алматы": "Almaty", "Астана": "Astana", "Пекин": "Beijing", "Сеул": "Seoul", "Токио": "Tokyo",
    "Стамбул": "Istanbul", "Шанхай": "Shanghai", "Ташкент": "Tashkent", "Гуанчжоу": "Guangzhou",
    "Дубай": "Dubai", "Доха": "Doha", "Ханой": "Hanoi", "Баку": "Baku", "Анталья": "Antalya",
    "Шымкент": "Shymkent", "Урумчи": "Urumqi",
}
PHRASES = {
    "Не включён (23 кг за доплату)": "Not included (23 kg for extra fee)",
    "Не включён": "Not included",
    "2 места по 32 кг": "2 pieces x 32 kg",
}


def tr(text):
    """Russian seed text -> English (cities, durations like '4 ч 40 м', baggage)."""
    if not text:
        return text
    if text in CITIES:
        return CITIES[text]
    if text in PHRASES:
        return PHRASES[text]
    text = re.sub(r"(\d+)\s*кг", r"\1 kg", text)
    text = re.sub(r"(\d+)\s*ч", r"\1h", text)
    text = re.sub(r"(\d+)\s*м", r"\1m", text)
    return text

START_DATE = date(2026, 12, 8)       # первый день расписания
DAYS = 122                           # сколько дней вперёд
REFERENCE_DATE = date(2026, 12, 3)   # "сегодня" для модели цен

AIRLINE_CODES = {
    "Air Astana": "KC", "SCAT": "DV", "FlyArystan": "FS", "Vietjet Qazaqstan": "VZ",
    "China Southern": "CZ", "China Eastern": "MU", "Air China": "CA", "Hainan Airlines": "HU",
    "Uzbekistan Airways": "HY", "Turkish Airlines": "TK", "Pegasus": "PC",
    "Azerbaijan Airlines": "J2", "Qatar Airways": "QR", "Emirates": "EK", "VietJet Air": "VJ",
}


def fmt_duration(minutes):
    h, m = divmod(minutes, 60)
    return f"{h} ч {m} м" if m else f"{h} ч"


def add_minutes(dep, minutes):
    h, m = map(int, dep.split(":"))
    total = h * 60 + m + minutes
    day_minutes = total % 1440
    return f"{day_minutes // 60:02d}:{day_minutes % 60:02d}", total // 1440


def dom(airline, dep, minutes, econ, hand, airport):
    """Внутренний рейс: время прибытия считается автоматически."""
    arr, offset = add_minutes(dep, minutes)
    prices = {"Economy": econ}
    if airline == "Air Astana":
        prices["Comfort"] = 178852
        prices["Business"] = 193500      # Business дороже Comfort (в исходных данных было наоборот)
    return dict(airline=airline, dep=dep, arr=arr, offset=offset, duration=fmt_duration(minutes),
                stops=0, via=None, layover=None, airport=airport, prices=prices,
                bag="Не включён (23 кг за доплату)", hand=hand)


def intl(airline, dep, arr, offset, duration, airport, prices, bag, hand, via=None, layover=None):
    return dict(airline=airline, dep=dep, arr=arr, offset=offset, duration=duration,
                stops=1 if via else 0, via=via, layover=layover, airport=airport,
                prices=prices, bag=bag, hand=hand)


def build_routes():
    routes = []

    # ---------- Алматы -> Астана (реальные данные) ----------
    A = "NQZ"
    routes.append(dict(destination="Астана", international=0, seats=120, flights=[
        dom("Air Astana", "06:50", 120, 27857, "8 кг", A), dom("Air Astana", "05:40", 120, 27857, "8 кг", A),
        dom("Air Astana", "07:45", 120, 31557, "8 кг", A), dom("Air Astana", "10:10", 110, 43467, "8 кг", A),
        dom("Air Astana", "11:45", 115, 35256, "8 кг", A), dom("Air Astana", "15:05", 115, 39378, "8 кг", A),
        dom("Air Astana", "17:40", 120, 39378, "8 кг", A), dom("Air Astana", "19:25", 110, 39378, "8 кг", A),
        dom("Air Astana", "16:25", 115, 47991, "8 кг", A), dom("Air Astana", "20:40", 115, 43467, "8 кг", A),
        dom("SCAT", "07:40", 100, 25958, "10 кг", A), dom("SCAT", "13:00", 105, 25958, "10 кг", A),
        dom("SCAT", "05:25", 100, 25958, "10 кг", A), dom("SCAT", "17:05", 100, 25958, "10 кг", A),
        dom("SCAT", "23:40", 105, 25958, "10 кг", A),
        dom("FlyArystan", "09:50", 120, 39193, "7 кг", A), dom("FlyArystan", "15:00", 115, 39193, "7 кг", A),
        dom("FlyArystan", "18:00", 120, 39193, "7 кг", A), dom("FlyArystan", "21:50", 120, 39193, "7 кг", A),
        dom("Vietjet Qazaqstan", "00:20", 115, 32747, "7 кг", A),
    ]))

    # ---------- Алматы -> Пекин (реальные данные) ----------
    routes.append(dict(destination="Пекин", international=1, seats=180, flights=[
        intl("China Southern", "23:15", "06:55", 1, "4 ч 40 м", "PKX",
             {"Economy": 138023, "Comfort": 635262, "Business": 628090}, "23 кг", "8 кг"),
        intl("Air China", "21:20", "05:20", 1, "5 ч", "PEK",
             {"Economy": 137532, "Comfort": 642042, "Business": 640589}, "23 кг", "5 кг"),
        intl("China Eastern", "20:50", "11:25", 1, "11 ч 35 м", "PKX",
             {"Economy": 132196, "Comfort": 589391, "Business": 574717}, "23 кг", "8 кг", "Шанхай"),
        intl("China Eastern", "20:50", "13:00", 1, "13 ч 10 м", "PEK",
             {"Economy": 133821, "Comfort": 589391, "Business": 574717}, "23 кг", "8 кг", "Шанхай"),
        intl("Air Astana", "10:10", "22:15", 0, "9 ч 5 м", "PEK",
             {"Comfort": 639682, "Business": 639682}, "2 места по 32 кг", "8 кг", "Астана"),
        intl("Hainan Airlines", "23:10", "07:50", 2, "29 ч 40 м", "PKX",
             {"Economy": 149714, "Comfort": 607095, "Business": 607095}, "23 кг", "8 кг", "Ташкент"),
    ]))

    # ---------- Алматы -> Сеул (реальные данные) ----------
    routes.append(dict(destination="Сеул", international=1, seats=180, flights=[
        intl("Air Astana", "00:05", "09:55", 0, "5 ч 50 м", "ICN",
             {"Economy": 193319, "Business": 666546}, "23 кг", "8 кг"),
        intl("China Eastern", "20:50", "11:55", 1, "11 ч 5 м", "ICN",
             {"Economy": 148318, "Business": 745191}, "23 кг", "8 кг", "Шанхай", "3 ч 5 м"),
        intl("China Southern", "21:00", "13:15", 1, "12 ч 15 м", "ICN",
             {"Economy": 147364, "Business": 582249}, "23 кг", "8 кг", "Гуанчжоу", "3 ч 5 м"),
        intl("China Southern", "23:15", "12:25", 1, "9 ч 10 м", "GMP",
             {"Economy": 174310, "Business": 582249}, "23 кг", "8 кг", "Пекин", "2 ч 35 м"),
        intl("Air China", "21:20", "11:40", 1, "10 ч 20 м", "ICN",
             {"Economy": 205666, "Business": 833754}, "23 кг", "8 кг", "Пекин", "3 ч 20 м"),
        intl("Air Astana", "16:25", "06:50", 1, "10 ч 25 м", "ICN",
             {"Economy": 186471, "Business": 823175}, "23 кг", "8 кг", "Астана", "2 ч"),
        intl("Uzbekistan Airways", "17:25", "08:40", 1, "11 ч 15 м", "ICN",
             {"Economy": 262665, "Business": 892358}, "23 кг", "8 кг", "Ташкент", "3 ч 35 м"),
        intl("Emirates", "16:15", "16:55", 1, "20 ч 40 м", "ICN",
             {"First": 2720642}, "2 места по 32 кг", "7 кг", "Дубай", "7 ч"),
    ]))

    # ---------- Алматы -> Токио (реальные данные, прямых рейсов нет) ----------
    routes.append(dict(destination="Токио", international=1, seats=180, flights=[
        intl("China Southern", "23:15", "14:05", 1, "10 ч 50 м", "HND",
             {"Economy": 224230, "Business": 1031329}, "23 кг", "8 кг", "Пекин", "2 ч 50 м"),
        intl("Air Astana", "00:05", "15:15", 0, "11 ч 10 м", "NRT",
             {"Economy": 256479, "Business": 739075}, "23 кг", "8 кг", "Сеул", "2 ч 45 м"),
        intl("Air Astana", "00:05", "18:20", 0, "14 ч 15 м", "NRT",
             {"Economy": 187666, "Business": 577176}, "23 кг", "8 кг", "Сеул", "6 ч 5 м"),
        intl("Air China", "21:20", "12:50", 1, "11 ч 30 м", "HND",
             {"Economy": 252963, "Business": 808725}, "23 кг", "8 кг", "Пекин", "3 ч 20 м"),
        intl("China Eastern", "20:50", "12:50", 1, "12 ч", "NRT",
             {"Economy": 317093, "Business": 1275943}, "23 кг", "8 кг", "Шанхай", "3 ч 35 м"),
        intl("Qatar Airways", "03:00", "22:55", 0, "15 ч 55 м", "HND",
             {"Economy": 266742, "Business": 1435351}, "23 кг", "8 кг", "Доха", "1 ч"),
        intl("Emirates", "16:15", "13:10", 1, "16 ч 55 м", "NRT",
             {"Comfort": 650439, "Business": 1542342}, "2 места по 32 кг", "7 кг", "Дубай", "2 ч 15 м"),
        intl("VietJet Air", "07:00", "08:00", 1, "21 ч", "NRT",
             {"Comfort": 579237}, "23 кг", "7 кг", "Ханой", "9 ч 50 м"),
    ]))

    # ---------- Алматы -> Стамбул (реальные данные) ----------
    routes.append(dict(destination="Стамбул", international=1, seats=180, flights=[
        intl("Turkish Airlines", "06:20", "10:55", 0, "6 ч 35 м", "IST",
             {"Economy": 123970, "Business": 732165}, "23 кг", "8 кг"),
        intl("Turkish Airlines", "10:25", "14:55", 0, "6 ч 30 м", "IST",
             {"Economy": 123970, "Business": 732165}, "23 кг", "8 кг"),
        intl("Air Astana", "16:50", "21:20", 0, "6 ч 30 м", "IST",
             {"Economy": 113264, "Business": 557022}, "23 кг", "8 кг"),
        intl("Azerbaijan Airlines", "02:35", "09:35", 0, "9 ч", "SAW",
             {"Economy": 150018, "Business": 332382}, "23 кг", "8 кг", "Баку", "1 ч 55 м"),
        intl("Pegasus", "04:00", "11:20", 0, "9 ч 20 м", "SAW",
             {"Economy": 88928}, "Не включён", "8 кг", "Анталья", "1 ч 50 м"),
        intl("Qatar Airways", "03:00", "12:20", 0, "11 ч 20 м", "IST",
             {"Economy": 147214, "Business": 469718}, "23 кг", "8 кг", "Доха", "55 м"),
        intl("Air Astana", "20:40", "06:35", 1, "11 ч 55 м", "IST",
             {"Economy": 290748, "Business": 917907}, "23 кг", "8 кг", "Астана", "4 ч"),
        intl("SCAT", "22:40", "09:40", 1, "13 ч", "IST",
             {"Economy": 87961}, "23 кг", "8 кг", "Шымкент", "6 ч 15 м"),
    ]))

    # ---------- Алматы -> Шанхай (ОРИЕНТИРОВОЧНЫЕ данные, не с сайта) ----------
    routes.append(dict(destination="Шанхай", international=1, seats=180, flights=[
        intl("China Eastern", "20:50", "05:20", 1, "5 ч 30 м", "PVG",
             {"Economy": 150000, "Comfort": 600000, "Business": 640000}, "23 кг", "8 кг"),
        intl("China Southern", "09:20", "22:10", 0, "9 ч 50 м", "PVG",
             {"Economy": 146000, "Business": 610000}, "23 кг", "8 кг", "Урумчи", "3 ч 10 м"),
        intl("Air China", "21:20", "14:30", 1, "14 ч 10 м", "PVG",
             {"Economy": 155000, "Comfort": 620000, "Business": 655000}, "23 кг", "8 кг", "Пекин", "3 ч 20 м"),
    ]))

    return routes


def build_reverse_routes():
    """Астана -> Алматы (реальные данные)."""
    A = "ALA"
    return dict(origin="Астана", destination="Алматы", international=0, seats=120, flights=[
        dom("Air Astana", "09:55", 120, 30167, "8 кг", A), dom("Air Astana", "08:45", 105, 30167, "8 кг", A),
        dom("Air Astana", "07:10", 120, 30167, "8 кг", A), dom("Air Astana", "18:00", 120, 30167, "8 кг", A),
        dom("Air Astana", "20:40", 110, 30167, "8 кг", A), dom("Air Astana", "16:10", 105, 33867, "8 кг", A),
        dom("Air Astana", "19:25", 110, 33867, "8 кг", A), dom("Air Astana", "23:35", 110, 30167, "8 кг", A),
        dom("SCAT", "02:25", 110, 27425, "10 кг", A), dom("SCAT", "08:10", 100, 31405, "10 кг", A),
        dom("SCAT", "13:40", 100, 31405, "10 кг", A), dom("SCAT", "19:45", 105, 31405, "10 кг", A),
        dom("FlyArystan", "07:05", 120, 27773, "7 кг", A), dom("FlyArystan", "12:30", 120, 27773, "7 кг", A),
        dom("FlyArystan", "21:00", 120, 27773, "7 кг", A),
        dom("Vietjet Qazaqstan", "21:40", 120, 30045, "7 кг", A),
    ])

# ======================= Extra routes: other cities (ESTIMATED data) =======================
FULL_SERVICE = {"Air Astana", "Turkish Airlines", "Emirates", "Qatar Airways",
                "China Southern", "China Eastern", "Air China", "Uzbekistan Airways"}
LOW_COST = {"SCAT": 0.92, "FlyArystan": 0.88, "Pegasus": 0.80}      # price factor of low-cost airlines

UTC = {"Almaty": 5, "Astana": 5, "Shymkent": 5, "Aktau": 5, "Atyrau": 5, "Karaganda": 5, "Aktobe": 5,
       "Tashkent": 5, "Bishkek": 6, "Dubai": 4, "Istanbul": 3,
       "Beijing": 8, "Shanghai": 8, "Seoul": 9, "Tokyo": 9}
AIRPORT = {"Almaty": "ALA", "Astana": "NQZ", "Shymkent": "CIT", "Aktau": "SCO", "Atyrau": "GUW",
           "Karaganda": "KGF", "Aktobe": "AKX", "Tashkent": "TAS", "Bishkek": "FRU",
           "Dubai": "DXB", "Istanbul": "IST"}


def one_way(origin, dest, minutes, econ, airlines, times, intl=False, via=None, layover=None):
    """One direction of a route: a flight for every departure time, prices are generated."""
    flights = []
    for i, dep in enumerate(times):
        airline = airlines[i % len(airlines)]
        price = int(round(econ * LOW_COST.get(airline, 1.0) * (1 + 0.03 * (i % 3)) / 100) * 100)
        prices = {"Economy": price}
        full = airline in FULL_SERVICE
        if full:
            prices["Comfort"] = int(round(price * 2.1 / 100) * 100)
            prices["Business"] = int(round(price * 3.6 / 100) * 100)
        # local arrival time = departure + flight time + time zone difference
        arr, offset = add_minutes(dep, minutes + (UTC[dest] - UTC[origin]) * 60)
        flights.append(dict(
            airline=airline, dep=dep, arr=arr, offset=offset, duration=fmt_duration(minutes),
            stops=1 if via else 0, via=via, layover=layover, airport=AIRPORT[dest], prices=prices,
            bag="23 kg" if (full or intl) else "Not included (23 kg for extra fee)",
            hand="8 kg" if full else "7 kg"))
    return dict(origin=origin, destination=dest, international=1 if intl else 0,
                seats=180 if intl else 120, flights=flights)


def pair(a, b, minutes, econ, airlines, times_ab, times_ba, intl=False):
    return [one_way(a, b, minutes, econ, airlines, times_ab, intl),
            one_way(b, a, minutes, econ, airlines, times_ba, intl)]


def build_extra_routes():
    r = []
    # ---- Kazakhstan domestic (both directions) ----
    r += pair("Almaty", "Shymkent", 100, 21000, ["SCAT", "Air Astana", "FlyArystan"],
              ["06:30", "10:15", "14:40", "19:20"], ["08:00", "12:30", "16:45", "21:00"])
    r += pair("Almaty", "Aktau", 200, 52000, ["Air Astana", "SCAT"],
              ["03:30", "11:00", "18:20"], ["06:40", "14:10", "22:30"])
    r += pair("Almaty", "Atyrau", 215, 55000, ["Air Astana", "SCAT", "FlyArystan"],
              ["05:50", "13:30"], ["09:40", "17:10"])
    r += pair("Almaty", "Karaganda", 115, 32000, ["SCAT", "Air Astana"],
              ["07:20", "16:10"], ["10:00", "19:30"])
    r += pair("Almaty", "Aktobe", 200, 50000, ["Air Astana", "SCAT"],
              ["06:00", "15:30"], ["09:50", "19:15"])
    r += pair("Astana", "Shymkent", 125, 29000, ["Air Astana", "SCAT"],
              ["07:10", "13:40", "20:05"], ["09:30", "16:00", "22:15"])
    r += pair("Astana", "Aktau", 170, 48000, ["Air Astana", "SCAT"],
              ["05:40", "14:30"], ["09:00", "18:45"])
    r += pair("Astana", "Atyrau", 165, 47000, ["Air Astana", "SCAT"],
              ["08:20", "17:00"], ["11:30", "20:40"])

    # ---- International from other cities (both directions) ----
    r += pair("Almaty", "Dubai", 240, 110000, ["Air Astana", "Emirates"],
              ["04:30", "13:20", "22:10"], ["08:40", "17:30", "02:20"], intl=True)
    r += pair("Almaty", "Tashkent", 105, 48000, ["Air Astana", "Uzbekistan Airways"],
              ["07:40", "15:20"], ["10:30", "18:50"], intl=True)
    r += pair("Almaty", "Bishkek", 60, 28000, ["SCAT", "Air Astana"],
              ["08:10", "17:40"], ["10:20", "19:50"], intl=True)
    r += pair("Astana", "Istanbul", 330, 135000, ["Turkish Airlines", "Air Astana"],
              ["02:50", "10:30"], ["13:40", "21:15"], intl=True)
    r += pair("Astana", "Dubai", 300, 120000, ["Air Astana", "Emirates"],
              ["05:20", "15:00"], ["09:30", "19:40"], intl=True)
    r += pair("Shymkent", "Istanbul", 330, 125000, ["Turkish Airlines", "Pegasus"],
              ["03:30", "11:10"], ["14:20", "22:00"], intl=True)

    # ---- Return flights to Almaty (the way there is already in build_routes) ----
    r.append(one_way("Beijing", "Almaty", 280, 140000, ["China Southern", "Air China"],
                     ["09:30", "15:10"], intl=True))
    r.append(one_way("Shanghai", "Almaty", 350, 150000, ["China Eastern"],
                     ["08:20", "23:10"], intl=True))
    r.append(one_way("Seoul", "Almaty", 350, 190000, ["Air Astana"],
                     ["10:00", "18:30"], intl=True))
    r.append(one_way("Tokyo", "Almaty", 840, 230000, ["Air Astana", "China Southern"],
                     ["10:00"], intl=True, via="Seoul", layover="3h"))
    r.append(one_way("Istanbul", "Almaty", 360, 125000, ["Turkish Airlines", "Air Astana"],
                     ["08:00", "16:40"], intl=True))
    return r 

HOLIDAYS = [   # (first day, last day, price factor)
    (date(2026, 12, 15), date(2026, 12, 18), 1.08),   # Independence Day
    (date(2026, 12, 25), date(2027, 1, 4), 1.20),     # New Year
    (date(2027, 1, 10), date(2027, 2, 20), 0.92),     # low season
    (date(2027, 3, 6), date(2027, 3, 9), 1.10),       # 8 March
    (date(2027, 3, 19), date(2027, 3, 24), 1.12),     # Nauryz
]


def day_price(base, day):
    """Price model for a given day (simplified)."""
    k = 1.0
    if day.weekday() in (4, 6):          # Friday and Sunday
        k *= 1.08
    delta = (day - REFERENCE_DATE).days
    if delta <= 3:
        k *= 1.10                        # departure very soon
    elif delta >= 8:
        k *= 0.95                        # booked in advance
    for start, end, factor in HOLIDAYS:
        if start <= day <= end:
            k *= factor
    return round(base * k)

def normalize(prices):
    """Business всегда дороже Comfort."""
    p = dict(prices)
    if "Comfort" in p and "Business" in p and p["Business"] <= p["Comfort"]:
        p["Business"] = int(round(p["Comfort"] * 1.07 / 100) * 100)
    return p


# ======================= FULL COVERAGE: every city pair gets flights (ESTIMATED) =======================
from math import radians, sin, cos, asin, sqrt

KAZAKHSTAN = {"Almaty", "Astana", "Shymkent", "Aktau", "Atyrau", "Karaganda", "Aktobe"}
HUBS = ("Almaty", "Astana")
COORDS = {   # (latitude, longitude) of the 15 selectable cities
    "Almaty": (43.35, 77.04), "Astana": (51.02, 71.47), "Shymkent": (42.36, 69.48),
    "Aktau": (43.86, 51.09), "Atyrau": (47.12, 51.82), "Karaganda": (49.67, 73.33),
    "Aktobe": (50.25, 57.21), "Tashkent": (41.26, 69.28), "Bishkek": (43.06, 74.48),
    "Dubai": (25.25, 55.36), "Istanbul": (41.26, 28.74), "Beijing": (40.08, 116.58),
    "Shanghai": (31.14, 121.80), "Seoul": (37.46, 126.44), "Tokyo": (35.55, 139.78),
}
CODES = dict(AIRPORT, Beijing="PEK", Shanghai="PVG", Seoul="ICN", Tokyo="HND")
MIN_ECONOMY, MIN_COMFORT, MIN_BUSINESS = 5, 3, 4
TIME_POOL = ["01:10", "03:40", "06:15", "08:50", "10:35", "12:25",
             "14:10", "15:50", "17:30", "19:15", "21:20", "23:05"]
CHINA = ["China Southern", "Air China", "China Eastern", "Air Astana"]
POOLS = {"Dubai": ["Air Astana", "Emirates"], "Istanbul": ["Turkish Airlines", "Air Astana"],
         "Tashkent": ["Uzbekistan Airways", "Air Astana"], "Bishkek": ["Air Astana"],
         "Beijing": CHINA, "Shanghai": CHINA, "Seoul": CHINA, "Tokyo": CHINA}


def km(a, b):
    la1, lo1 = map(radians, COORDS[a])
    la2, lo2 = map(radians, COORDS[b])
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def fly_minutes(a, b):
    return int(round((km(a, b) / 780 * 60 + 40) / 5) * 5)


def is_intl(a, b):
    return not (a in KAZAKHSTAN and b in KAZAKHSTAN)


def model_econ(a, b):
    d = km(a, b)
    price = 30000 + 30 * d if is_intl(a, b) else 9000 + 16 * d
    return int(round(price / 100) * 100)


def best_hub(a, b):
    options = [h for h in HUBS if h not in (a, b)]
    return min(options, key=lambda h: km(a, h) + km(h, b))


def airline_pool(a, b):
    foreign = [c for c in (b, a) if c not in KAZAKHSTAN]
    return POOLS[foreign[0]] if foreign else ["Air Astana"]


def make_flight(airline, dep, a, b, econ, minutes, via=None, layover=0):
    comfort_k, business_k = (2.4, 3.8) if is_intl(a, b) else (2.1, 3.6)
    arr, offset = add_minutes(dep, minutes + (UTC[b] - UTC[a]) * 60)
    return dict(
        airline=airline, dep=dep, arr=arr, offset=offset, duration=fmt_duration(minutes),
        stops=1 if via else 0, via=via, layover=fmt_duration(layover) if via else None,
        airport=CODES[b],
        prices={"Economy": econ,
                "Comfort": int(round(econ * comfort_k / 100) * 100),
                "Business": int(round(econ * business_k / 100) * 100)},
        bag="23 kg", hand="8 kg")


def ensure_coverage(all_routes):
    """Every ordered pair of cities gets at least 5 Economy, 3 Comfort and 4 Business flights per day."""
    by_pair = {}
    for r in all_routes:
        by_pair.setdefault((tr(r["origin"]), tr(r["destination"])), []).append(r)

    for a in COORDS:
        for b in COORDS:
            if a == b:
                continue
            routes = by_pair.get((a, b), [])
            flights = [f for r in routes for f in r["flights"]]
            need = max(MIN_ECONOMY - sum("Economy" in f["prices"] for f in flights),
                       MIN_COMFORT - sum("Comfort" in f["prices"] for f in flights),
                       MIN_BUSINESS - sum("Business" in f["prices"] for f in flights), 0)
            if need == 0:
                continue

            if routes:                                   # route exists: add the missing flights
                target = routes[0]
                econ_list = sorted(f["prices"]["Economy"] for f in flights if "Economy" in f["prices"])
                base = econ_list[len(econ_list) // 2] if econ_list else model_econ(a, b)
                direct = any(f["stops"] == 0 for f in flights)
                vias = [tr(f["via"]) for f in flights if f["via"]]
            else:                                        # no route at all: connecting flights via a hub
                target = dict(origin=a, destination=b, international=1 if is_intl(a, b) else 0,
                              seats=180 if is_intl(a, b) else 120, flights=[])
                all_routes.append(target)
                base = int(round(model_econ(a, b) * 0.9 / 100) * 100)
                direct, vias = False, []

            used = {f["dep"] for f in flights}
            times = [t for t in TIME_POOL if t not in used] or TIME_POOL
            pool = airline_pool(a, b)
            for i in range(need):
                dep = times[i % len(times)]
                airline = pool[i % len(pool)]
                econ = int(round(base * (1 + 0.04 * (i % 4)) / 100) * 100)
                if direct:
                    target["flights"].append(make_flight(airline, dep, a, b, econ, fly_minutes(a, b)))
                else:
                    via = vias[i % len(vias)] if vias else best_hub(a, b)
                    layover = 120 + 30 * (i % 4)
                    if via in COORDS and via not in (a, b):
                        minutes = fly_minutes(a, via) + layover + fly_minutes(via, b)
                    else:
                        minutes = int(round(fly_minutes(a, b) * 1.25 / 5) * 5) + layover
                    target["flights"].append(make_flight(airline, dep, a, b, econ, minutes, via, layover))


def seed_flights():
    conn = Database().connect()
    conn.executescript("""
        CREATE INDEX IF NOT EXISTS idx_flights_route ON flights(origin, destination, departure);
        CREATE INDEX IF NOT EXISTS idx_flights_departure ON flights(departure);
        CREATE INDEX IF NOT EXISTS idx_classes_flight ON flight_classes(flight_id);
    """)
    if conn.execute("SELECT COUNT(*) FROM flights").fetchone()[0] > 0:
        conn.close()
        return

    all_routes = [dict(origin="Алматы", **r) for r in build_routes()]
    all_routes.append(build_reverse_routes())
    all_routes.extend(build_extra_routes())
    ensure_coverage(all_routes)

    counters = {}
    for route in all_routes:
        for fl in route["flights"]:
            code = AIRLINE_CODES.get(fl["airline"], "XX")
            counters[code] = counters.get(code, 100) + 1
            fl["number"] = f"{code}{counters[code]}"
            fl["prices"] = normalize(fl["prices"])

    flight_rows, class_rows, next_id = [], [], 1
    for route in all_routes:
        origin, dest = tr(route["origin"]), tr(route["destination"])
        static = []
        for fl in route["flights"]:
            head = (fl["number"], fl["airline"], origin, dest, fl["airport"])
            tail = (fl["arr"], fl["offset"], tr(fl["duration"]), route["international"], fl["stops"],
                    tr(fl["via"]), tr(fl["layover"]), tr(fl["bag"]), tr(fl["hand"]), route["seats"])
            static.append((fl, head, tail))
        for i in range(DAYS):
            day = START_DATE + timedelta(days=i)
            for fl, head, tail in static:
                flight_rows.append((next_id,) + head + (f"{day.isoformat()} {fl['dep']}",) + tail)
                for class_name, base in fl["prices"].items():
                    class_rows.append((next_id, class_name, day_price(base, day)))
                next_id += 1

    conn.executemany(
        """INSERT INTO flights (id, flight_number, airline, origin, destination, dest_airport, departure,
           arrival, arrival_day_offset, duration, is_international, stops, layover_city,
           layover_duration, baggage, hand_luggage, total_seats)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", flight_rows)
    conn.executemany("INSERT INTO flight_classes (flight_id, class_name, price) VALUES (?,?,?)", class_rows)
    conn.commit()
    conn.close()