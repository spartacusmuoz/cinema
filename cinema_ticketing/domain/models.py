from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple
import uuid


class OrderStatus(str, Enum):
    CREATED = "CREATED"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    email: str


@dataclass(frozen=True)
class Film:
    film_id: str
    title: str
    duration_minutes: int


@dataclass(frozen=True)
class Seat:
    row: int
    number: int

    def code(self) -> str:
        # es. A-10
        row_letter = chr(ord("A") + self.row - 1)
        return f"{row_letter}-{self.number}"


@dataclass
class Auditorium:
    auditorium_id: str
    name: str
    rows: int
    seats_per_row: int
    # mapping showtime_id -> set of reserved Seat codes
    _reservations: Dict[str, Set[str]] = field(default_factory=dict)

    def all_seats(self) -> List[Seat]:
        return [Seat(r, s) for r in range(1, self.rows + 1) for s in range(1, self.seats_per_row + 1)]

    def reserved_seat_codes(self, showtime_id: str) -> Set[str]:
        return set(self._reservations.get(showtime_id, set()))

    def is_seat_available(self, showtime_id: str, seat: Seat) -> bool:
        return seat.code() not in self.reserved_seat_codes(showtime_id)

    def reserve(self, showtime_id: str, seat: Seat) -> None:
        self._reservations.setdefault(showtime_id, set())
        if seat.code() in self._reservations[showtime_id]:
            raise ValueError(f"Seat {seat.code()} is already reserved.")
        self._reservations[showtime_id].add(seat.code())

    def release(self, showtime_id: str, seat: Seat) -> None:
        if showtime_id in self._reservations:
            self._reservations[showtime_id].discard(seat.code())


@dataclass(frozen=True)
class Showtime:
    showtime_id: str
    film: Film
    auditorium_id: str
    starts_at: datetime
    price_eur: float


@dataclass
class Order:
    order_id: str
    customer: Customer
    showtime: Showtime
    seat: Seat
    status: OrderStatus = OrderStatus.CREATED
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    order_id: str
    customer_name: str
    film_title: str
    starts_at: datetime
    auditorium_name: str
    seat_code: str
    price_eur: float
    qr_payload: str


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"
