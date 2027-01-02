"""Synthetic rows of the demo estate: the same on every computer, with no personal data.

The estate ends on ``AS_OF``. On its last three days the finance system delivered no Swiss franc
rate, so the nightly load drops Swiss orders. Someone who follows the falling revenue upstream
arrives at that gap. Everything else is even from day to day, because countries, channels and
payment methods take turns: the gap has to be the only thing that ``oparel observe`` reports.
"""

from __future__ import annotations

import random
import sqlite3
from collections.abc import Iterable, Iterator
from datetime import date, timedelta

START = date(2025, 6, 1)
AS_OF = date(2026, 11, 30)
RATE_GAP_FROM = date(2026, 11, 28)

_SEED = 20261130
_COUNTRIES = (
    ("AT", "Austria", "EUR", 0.20),
    ("CH", "Switzerland", "CHF", 0.081),
    ("DE", "Germany", "EUR", 0.19),
    ("FR", "France", "EUR", 0.20),
    ("GB", "United Kingdom", "GBP", 0.20),
    ("IT", "Italy", "EUR", 0.22),
)
# Orders take turns in this order, so that every day has the same mix of countries.
_TURNS = ("DE", "CH", "AT", "DE", "FR", "CH", "DE", "GB", "AT", "CH", "DE", "IT")
_SEGMENTS = ("private", "private", "private", "business", "business", "public")
_CHANNELS = ("web", "app", "web", "phone", "web")
_LINES = (1, 2, 3, 2, 1, 3, 2)
_METHODS = ("card", "transfer", "card", "wallet")
_PAYMENT_DAYS = (2, 5, 9, 14, 21, 28, 33, 40)
_REASONS = ("wrong_size", "damaged", "not_as_described", "late", "changed_mind")
_CARRIERS = ("north", "alpine", "parcel")
_CATEGORIES = {
    "Outdoor": ("Tents", "Backpacks", "Cooking"),
    "Cycling": ("Helmets", "Lights", "Bags"),
    "Home": ("Lamps", "Storage", "Textiles"),
}
_SITES = (
    ("W01", "Main warehouse", "AT"), ("W02", "Alpine depot", "CH"), ("W03", "Hub north", "DE"),
)
_RATES = {"EUR": 1.0, "CHF": 1.04, "GBP": 1.16}
_PRODUCTS = 96
_CUSTOMERS = 480
_SUPPLIERS = 14


def fill_sources(connection: sqlite3.Connection) -> None:
    """Fill the attached databases ``shop``, ``erp`` and ``finance``."""
    chance = random.Random(_SEED)
    prices = _fill_products(connection, chance)
    countries = _fill_customers(connection, chance)
    _fill_rates(connection, chance)
    lines = _fill_orders(connection, chance, prices, countries)
    _fill_finance(connection, chance, lines)
    _fill_erp(connection, chance, prices)


def _days(start: date, end: date) -> Iterator[date]:
    for number in range((end - start).days + 1):
        yield start + timedelta(days=number)


def _month_ends() -> Iterator[date]:
    for day in _days(START, AS_OF):
        if (day + timedelta(days=1)).day == 1:
            yield day


def _sku(product: int) -> str:
    return f"A-{1000 + product}"


def _pick(chance: random.Random, values: tuple[str, ...]) -> str:
    return values[int(chance.random() * len(values))]


def _between(chance: random.Random, low: int, high: int) -> int:
    return low + int(chance.random() * (high - low + 1))


def _customer(chance: random.Random, country: str, countries: list[str]) -> int:
    """Someone who lives there; those with a low number buy more often."""
    key = int(chance.random() ** 1.4 * len(countries))
    while countries[key % len(countries)] != country:
        key += 1
    return key % len(countries) + 1


def _insert(connection: sqlite3.Connection, table: str, rows: Iterable[tuple[object, ...]]) -> None:
    values = list(rows)
    if values:
        marks = ", ".join("?" for _ in values[0])
        connection.executemany(f"INSERT INTO {table} VALUES ({marks})", values)


def _fill_products(connection: sqlite3.Connection, chance: random.Random) -> list[float]:
    """Products exist in the shop and, under the same number, as articles in the ERP."""
    categories: list[tuple[object, ...]] = []
    leaves: list[int] = []
    for name, children in _CATEGORIES.items():
        parent = len(categories) + 1
        categories.append((parent, None, name))
        for child in children:
            leaves.append(len(categories) + 1)
            categories.append((len(categories) + 1, parent, child))
    _insert(connection, "shop.categories", categories)
    _insert(connection, "erp.ART_GRP", (
        (f"G{key:02d}", name) for key, parent, name in categories if parent is not None
    ))
    prices = [round(12 + chance.random() ** 2 * 320, 2) for _ in range(_PRODUCTS)]
    _insert(connection, "shop.products", (
        (key, _sku(key), leaves[key % len(leaves)], f"Product {key:03d}", prices[key - 1],
         int(key % 17 != 0))
        for key in range(1, _PRODUCTS + 1)
    ))
    _insert(connection, "erp.ART_MST", (
        (_sku(key), f"G{leaves[key % len(leaves)]:02d}", f"PROD {key:03d}",
         round(prices[key - 1] * (0.48 + chance.random() * 0.16), 2), "PC", 0)
        for key in range(1, _PRODUCTS + 1)
    ))
    _insert(connection, "shop.promotions", (
        (1, "SUMMER25", 0.15, "2025-07-01", "2025-07-20"),
        (2, "WINTER25", 0.20, "2025-11-24", "2025-12-08"),
        (3, "SPRING26", 0.10, "2026-03-09", "2026-03-30"),
        (4, "SUMMER26", 0.15, "2026-07-01", "2026-07-20"),
    ))
    return prices


def _fill_customers(connection: sqlite3.Connection, chance: random.Random) -> list[str]:
    _insert(connection, "shop.countries", _COUNTRIES)
    countries = [_TURNS[key % len(_TURNS)] for key in range(_CUSTOMERS)]
    _insert(connection, "shop.customers", (
        (key, f"C-{key:05d}", _pick(chance, _SEGMENTS), country,
         str(START + timedelta(days=_between(chance, -600, 60))), int(chance.random() < 0.4))
        for key, country in enumerate(countries, 1)
    ))
    _insert(connection, "shop.addresses", (
        (2 * key + offset - 2, key, kind, f"{1000 + (key * 37) % 8999}", country)
        for key, country in enumerate(countries, 1)
        for offset, kind in enumerate(("invoice", "delivery")[: 1 + key % 2], 1)
    ))
    return countries


def _fill_rates(connection: sqlite3.Connection, chance: random.Random) -> None:
    rows: list[tuple[object, ...]] = []
    for currency, center in _RATES.items():
        rate = center
        for day in _days(START, AS_OF):
            if currency != "EUR":
                rate += (center - rate) * 0.05 + (chance.random() - 0.5) * 0.006
            if currency != "CHF" or day < RATE_GAP_FROM:
                rows.append((currency, str(day), round(rate, 4)))
    _insert(connection, "finance.exchange_rates", rows)


def _fill_orders(
    connection: sqlite3.Connection, chance: random.Random, prices: list[float],
    countries: list[str],
) -> list[tuple[int, date, int, str, float]]:
    """Orders with their lines; returns what finance needs to write the invoices."""
    currencies = {code: currency for code, _, currency, _ in _COUNTRIES}
    orders: list[tuple[object, ...]] = []
    items: list[tuple[object, ...]] = []
    returns: list[tuple[object, ...]] = []
    shipments: list[tuple[object, ...]] = []
    invoices: list[tuple[int, date, int, str, float]] = []
    promotions = [
        (key, rate, date.fromisoformat(first), date.fromisoformat(last))
        for key, rate, first, last in connection.execute(
            "SELECT promotion_id, discount_rate, starts_on, ends_on FROM shop.promotions"
        )
    ]
    for day in _days(START, AS_OF):
        season = 1.45 if day.month in {11, 12} else 1.2 if day.month in {5, 6} else 1.0
        growth = 1 + (day - START).days / 1600
        promotion = next((item for item in promotions if item[2] <= day <= item[3]), None)
        for _ in range(round(21 * season * growth)):
            order = len(orders) + 1
            customer = _customer(chance, _TURNS[order % len(_TURNS)], countries)
            country = countries[customer - 1]
            completed = order % 31 != 0
            orders.append((
                order, customer, promotion[0] if promotion else None, str(day),
                _CHANNELS[order % len(_CHANNELS)], "completed" if completed else "cancelled",
                currencies[country],
            ))
            net = 0.0
            for _ in range(_LINES[order % len(_LINES)]):
                item = len(items) + 1
                product = 1 + int(chance.random() ** 1.6 * _PRODUCTS)
                quantity = _between(chance, 1, 3)
                discount = round(
                    prices[product - 1] * quantity * (promotion[1] if promotion else 0.0), 2)
                items.append((item, order, product, quantity, prices[product - 1], discount))
                net += prices[product - 1] * quantity - discount
                back = day + timedelta(days=_between(chance, 4, 20))
                if completed and item % 16 == 0 and back <= AS_OF:
                    returns.append((
                        len(returns) + 1, item, str(back), _between(chance, 1, quantity),
                        _REASONS[len(returns) % len(_REASONS)],
                    ))
            if completed:
                shipped = min(day + timedelta(days=order % 3), AS_OF)
                arrived = shipped + timedelta(days=_between(chance, 1, 4))
                shipments.append((
                    len(shipments) + 1, order, _pick(chance, _CARRIERS), str(shipped),
                    str(arrived) if arrived <= AS_OF else None,
                ))
                invoices.append((order, day, customer, country, round(net, 2)))
    _insert(connection, "shop.orders", orders)
    _insert(connection, "shop.order_items", items)
    _insert(connection, "shop.returns", returns)
    _insert(connection, "shop.shipments", shipments)
    _insert(connection, "shop.reviews", (
        (key, _between(chance, 1, _PRODUCTS), _between(chance, 1, _CUSTOMERS),
         _between(chance, 2, 5), str(START + timedelta(days=_between(chance, 10, 540))))
        for key in range(1, 601)
    ))
    return invoices


def _fill_finance(
    connection: sqlite3.Connection, chance: random.Random,
    orders: list[tuple[int, date, int, str, float]],
) -> None:
    taxes = {code: (currency, rate) for code, _, currency, rate in _COUNTRIES}
    invoices: list[tuple[object, ...]] = []
    payments: list[tuple[int, str, float]] = []
    credits: list[tuple[object, ...]] = []
    booked: dict[date, float] = {}
    for key, (order, day, customer, country, net) in enumerate(orders, 1):
        currency, rate = taxes[country]
        tax = round(net * rate, 2)
        invoices.append((
            key, order, f"C-{customer:05d}", str(day), str(day + timedelta(days=30)), net, tax,
            currency,
        ))
        booked[day] = booked.get(day, 0.0) + net
        paid = day + timedelta(days=_PAYMENT_DAYS[key % len(_PAYMENT_DAYS)])
        if key % 37 and paid <= AS_OF:
            payments.append((key, str(paid), round(net + tax, 2)))
        if chance.random() < 0.04 and day + timedelta(days=12) <= AS_OF:
            credits.append((
                len(credits) + 1, key, str(day + timedelta(days=12)), round(net * 0.4, 2)))
    _insert(connection, "finance.invoices", invoices)
    payments.sort(key=lambda item: (item[1], item[0]))
    _insert(connection, "finance.payments", (
        (number, *payment, _METHODS[number % len(_METHODS)])
        for number, payment in enumerate(payments, 1)
    ))
    _insert(connection, "finance.credit_notes", credits)
    _insert(connection, "finance.accounts", (
        ("1400", "Trade receivables", "asset"), ("1800", "Bank", "asset"),
        ("3400", "Trade payables", "liability"), ("4000", "Revenue", "income"),
        ("5000", "Cost of goods", "expense"),
    ))
    _insert(connection, "finance.ledger_entries", (
        (2 * number + offset + 1, account, str(day),
         round(amount, 2) if offset == 0 else 0, round(amount, 2) if offset else 0,
         f"SALES-{day:%Y%m%d}")
        for number, (day, amount) in enumerate(sorted(booked.items()))
        for offset, account in enumerate(("1400", "4000"))
    ))
    _insert(connection, "finance.budgets", (
        (f"{day:%Y-%m}", code, round(share * 21000 * (1 + (day - START).days / 1400), 0))
        for day in _month_ends()
        for code, share in (("AT", 2.0), ("CH", 2.5), ("DE", 3.4), ("FR", 1), ("GB", 1), ("IT", 1))
    ))


def _fill_erp(
    connection: sqlite3.Connection, chance: random.Random, prices: list[float],
) -> None:
    _insert(connection, "erp.LIF_MST", (
        (f"L{key:04d}", f"Supplier {key:02d}", ("AT", "DE", "IT", "PL", "CZ")[key % 5],
         (14, 30, 45)[key % 3])
        for key in range(1, _SUPPLIERS + 1)
    ))
    _insert(connection, "erp.LAG_MST", _SITES)
    headers: list[tuple[object, ...]] = []
    lines: list[tuple[object, ...]] = []
    receipts: list[tuple[object, ...]] = []
    moves: list[tuple[object, ...]] = []
    for day in _days(START, AS_OF):
        if day.weekday() != 1:
            continue
        for _ in range(_between(chance, 3, 6)):
            number = f"B{len(headers) + 1:05d}"
            supplier = _between(chance, 1, _SUPPLIERS)
            headers.append((
                number, f"L{supplier:04d}", str(day), "X" if chance.random() < 0.04 else "F"))
            # An order cannot name an article twice.
            first = _between(chance, 1, _PRODUCTS)
            for line in range(1, _between(chance, 2, 5)):
                product = 1 + (first + 31 * line) % _PRODUCTS
                promised = day + timedelta(days=_between(chance, 7, 21))
                quantity = _between(chance, 2, 12) * 10
                lines.append((
                    number, line, _sku(product), quantity,
                    round(prices[product - 1] * (0.46 + chance.random() * 0.1), 2), str(promised),
                ))
                booked = promised + timedelta(days=_between(chance, -2, 6 if supplier % 4 else 15))
                if booked <= AS_OF and chance.random() < 0.97:
                    site = _SITES[_between(chance, 0, 2)][0]
                    arrived = quantity if chance.random() < 0.9 else quantity - 10
                    receipts.append((
                        f"W{len(receipts) + 1:05d}", number, line, site, str(booked), arrived))
                    moves.append((
                        len(moves) + 1, _sku(product), site, "WE", str(booked), arrived))
    _insert(connection, "erp.BST_HDR", headers)
    _insert(connection, "erp.BST_POS", lines)
    _insert(connection, "erp.WE_BUC", receipts)
    _insert(connection, "erp.LAG_BEW", moves)
    _insert(connection, "erp.LAG_BST", (
        (_sku(product), site, str(day), _between(chance, 20, 160), _between(chance, 0, 15))
        for day in _month_ends()
        for product in range(1, _PRODUCTS + 1)
        for site, _, _ in _SITES
    ))
