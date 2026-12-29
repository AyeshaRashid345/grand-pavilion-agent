"""All business rules and CSV storage. The AI model cannot bypass anything written here."""
import csv
import os
import re
import secrets
import threading
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).parent
KB_TEXT = (BASE / "knowledge_base.md").read_text(encoding="utf-8")
TZ = ZoneInfo("Asia/Karachi")  # Colab runs on UTC, so the time zone must be explicit

# Menu is read from the knowledge base, so prices live in one place only
MENU = {
    m[1]: (m[2].strip(), int(m[3]))
    for m in re.finditer(r"^\| ([SMBRDK]\d) \| (.+?) \| (\d+) \|", KB_TEXT, re.M)
}
DELIVERY_FEES = {"clifton": 100, "dha": 150, "saddar": 200, "pechs": 250}
TABLES = {1: 2, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 4, 8: 6, 9: 6, 10: 10}

FILES = {
    "orders": ["order_id", "name", "email", "address", "items", "quantity", "total", "status", "created_at"],
    "reservations": ["reservation_id", "name", "email", "date", "start_time", "party_size", "table_no", "status"],
    "complaints": ["complaint_id", "order_id", "description", "status", "created_at"],
}
LOCK = threading.RLock()


class RuleError(ValueError):
    """A request that breaks a restaurant rule. The message is safe to show the customer."""


def now_pk() -> datetime:
    return datetime.now(TZ).replace(tzinfo=None)


# ---------- CSV helpers ----------
def _path(kind: str) -> Path:
    folder = Path(os.getenv("DATA_DIR", BASE / "data"))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{kind}.csv"


def read_rows(kind: str) -> list[dict]:
    path = _path(kind)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(kind: str, rows: list[dict]) -> None:
    with _path(kind).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FILES[kind])
        writer.writeheader()
        writer.writerows(rows)


def _new_id(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(3).upper()}"


# ---------- validation ----------
def clean(text: str, label: str) -> str:
    text = " ".join(str(text).split())
    if len(text) < 2:
        raise RuleError(f"Please give a valid {label}.")
    # stops spreadsheet formulas being injected into the CSV
    return "'" + text if text[0] in "=+-@" else text


def check_email(email: str) -> str:
    email = email.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._%+-]*@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}", email):
        raise RuleError("That email address is not valid.")
    return email


def opening_time(day: date) -> time:
    return time(14, 0) if day.weekday() == 4 else time(12, 0)  # 4 = Friday


# ---------- orders ----------
def quote_order(name, email, address, area, items: list[tuple[str, int]], now=None) -> dict:
    """Validate an order and calculate the total. Nothing is saved."""
    now = now or now_pk()
    if not opening_time(now.date()) <= now.time() <= time(22, 15):
        raise RuleError(
            f"Delivery orders are accepted today from {opening_time(now.date()):%H:%M} to 22:15 Pakistan time."
        )
    name, email, address = clean(name, "name"), check_email(email), clean(address, "address")
    key = area.strip().lower()
    if key not in DELIVERY_FEES:
        raise RuleError("We only deliver to Clifton, DHA, Saddar and PECHS.")
    if not items:
        raise RuleError("The order has no items.")

    totals: dict[str, int] = {}
    for code, qty in items:
        code = code.strip().upper()
        if code not in MENU:
            raise RuleError(f"{code} is not on the menu.")
        if qty < 1:
            raise RuleError("Quantity must be at least 1.")
        totals[code] = totals.get(code, 0) + qty
        if totals[code] > 20:
            raise RuleError("Maximum 20 of one item. Please ask the manager about larger orders.")

    subtotal = sum(MENU[c][1] * q for c, q in totals.items())
    if subtotal < 800:
        raise RuleError(f"Minimum order is Rs 800 before delivery. Current subtotal is Rs {subtotal}.")
    fee = DELIVERY_FEES[key]
    return {
        "name": name,
        "email": email,
        "address": f"{address}, {area.strip()}",
        "items": "; ".join(f"{q}x {MENU[c][0]}" for c, q in totals.items()),
        "quantity": sum(totals.values()),
        "subtotal": subtotal,
        "delivery_fee": fee,
        "total": subtotal + fee,
    }


def save_order(quote: dict, now=None) -> str:
    now = now or now_pk()
    if not opening_time(now.date()) <= now.time() <= time(22, 15):
        raise RuleError("Delivery ordering has closed for now.")
    with LOCK:
        rows = read_rows("orders")
        order_id = _new_id("GP")
        row = {k: quote.get(k, "") for k in FILES["orders"]}
        row.update(order_id=order_id, status="confirmed", created_at=now.isoformat(timespec="seconds"))
        write_rows("orders", rows + [row])
    return order_id


def _own_order(order_id: str, email: str) -> tuple[list[dict], dict]:
    rows = read_rows("orders")
    for row in rows:
        if row["order_id"] == order_id.strip().upper() and row["email"] == email.strip().lower():
            return rows, row
    # same message for wrong ID and wrong email, so nothing about other customers leaks
    raise RuleError("No order matches that Order ID and email.")


def order_status(order_id: str, email: str) -> dict:
    row = _own_order(order_id, email)[1]
    return {k: row[k] for k in ("order_id", "items", "total", "status", "created_at")}


def cancel_order(order_id: str, email: str, now=None) -> None:
    now = now or now_pk()
    with LOCK:
        rows, row = _own_order(order_id, email)
        if row["status"] != "confirmed":
            raise RuleError("This order is already cancelled.")
        if now - datetime.fromisoformat(row["created_at"]) > timedelta(minutes=5):
            raise RuleError("Orders can only be cancelled within 5 minutes of confirmation.")
        row["status"] = "cancelled"
        write_rows("orders", rows)


# ---------- reservations ----------
def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _free_table(rows, day: str, start: time, party: int):
    busy = {
        int(r["table_no"])
        for r in rows
        if r["date"] == day
        and r["status"] == "confirmed"
        and abs(_minutes(time.fromisoformat(r["start_time"])) - _minutes(start)) < 90
    }
    fits = sorted((seats, no) for no, seats in TABLES.items() if seats >= party and no not in busy)
    return fits[0][1] if fits else None


def _suggest(rows, day: date, start: time, party: int, now: datetime) -> list[str]:
    slots = []
    for m in range(_minutes(opening_time(day)), _minutes(time(21, 30)) + 1, 15):
        slot = time(m // 60, m % 60)
        if datetime.combine(day, slot) > now and _free_table(rows, day.isoformat(), slot, party):
            slots.append(slot)
    nearest = sorted(slots, key=lambda s: abs(_minutes(s) - _minutes(start)))[:3]
    return [f"{s:%H:%M}" for s in sorted(nearest)]


def book_table(name, email, day: str, start: str, party_size: int, now=None) -> dict:
    now = now or now_pk()
    name, email = clean(name, "name"), check_email(email)
    try:
        d = date.fromisoformat(day.strip())
        t = datetime.strptime(start.strip(), "%H:%M").time()
    except ValueError:
        raise RuleError("Please give a real date (YYYY-MM-DD) and time (HH:MM, 24 hour).")
    if party_size < 1:
        raise RuleError("Party size must be at least 1.")
    if party_size > 10:
        raise RuleError("For more than 10 people please contact the manager.")
    if datetime.combine(d, t) <= now:
        raise RuleError("That date and time is in the past.")
    if d > now.date() + timedelta(days=30):
        raise RuleError("Bookings open only 30 days ahead.")
    if not opening_time(d) <= t <= time(21, 30):
        raise RuleError(f"On that day bookings can start from {opening_time(d):%H:%M} to 21:30.")

    with LOCK:  # check and save together, so two users cannot get the same table
        rows = read_rows("reservations")
        table = _free_table(rows, d.isoformat(), t, party_size)
        if table is None:
            times = _suggest(rows, d, t, party_size, now)
            tip = f" Free times that day: {', '.join(times)}." if times else " Please try another date."
            raise RuleError("No suitable table is free at that time." + tip)
        row = dict(
            reservation_id=_new_id("RS"), name=name, email=email, date=d.isoformat(),
            start_time=f"{t:%H:%M}", party_size=party_size, table_no=table, status="confirmed",
        )
        write_rows("reservations", rows + [row])
    return row


def cancel_reservation(reservation_id: str, email: str, now=None) -> None:
    now = now or now_pk()
    with LOCK:
        rows = read_rows("reservations")
        for r in rows:
            if (r["reservation_id"] == reservation_id.strip().upper()
                    and r["email"] == email.strip().lower() and r["status"] == "confirmed"):
                if datetime.fromisoformat(f"{r['date']}T{r['start_time']}") - now < timedelta(hours=2):
                    raise RuleError("Reservations must be cancelled at least 2 hours ahead.")
                r["status"] = "cancelled"
                write_rows("reservations", rows)
                return
    raise RuleError("No active reservation matches that ID and email.")


# ---------- complaints ----------
def order_exists(order_id: str) -> bool:
    return any(r["order_id"] == order_id.strip().upper() for r in read_rows("orders"))


def add_complaint(order_id: str, description: str, now=None) -> str:
    now = now or now_pk()
    if not order_exists(order_id):
        raise RuleError("That Order ID does not exist. Please check it.")
    description = clean(description, "complaint description")
    with LOCK:
        rows = read_rows("complaints")
        complaint_id = _new_id("CP")
        write_rows("complaints", rows + [dict(
            complaint_id=complaint_id, order_id=order_id.strip().upper(), description=description,
            status="open", created_at=now.isoformat(timespec="seconds"),
        )])
    return complaint_id
