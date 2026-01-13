from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple
import base64
import json

from cinema_ticketing.domain.models import (
    Auditorium,
    Customer,
    Order,
    OrderStatus,
    Seat,
    Showtime,
    Ticket,
    new_id,
)
from cinema_ticketing.infrastructure.notification import AvailabilitySubscription, InMemoryNotificationBus
from cinema_ticketing.infrastructure.repositories import (
    AuditoriumRepository,
    FilmRepository,
    OrderRepository,
    ShowtimeRepository,
    TicketRepository,
)


class SeatAvailabilityService:
    def __init__(self, auditorium_repo: AuditoriumRepository):
        self._auditorium_repo = auditorium_repo

    def list_available_seats(self, showtime: Showtime, limit: int = 20) -> List[Seat]:
        auditorium = self._auditorium_repo.get(showtime.auditorium_id)
        available = []
        for seat in auditorium.all_seats():
            if auditorium.is_seat_available(showtime.showtime_id, seat):
                available.append(seat)
            if len(available) >= limit:
                break
        return available

    def is_any_seat_available(self, showtime: Showtime) -> bool:
        auditorium = self._auditorium_repo.get(showtime.auditorium_id)
        for seat in auditorium.all_seats():
            if auditorium.is_seat_available(showtime.showtime_id, seat):
                return True
        return False

    def reserve_seat(self, showtime: Showtime, seat: Seat) -> None:
        auditorium = self._auditorium_repo.get(showtime.auditorium_id)
        auditorium.reserve(showtime.showtime_id, seat)

    def release_seat(self, showtime: Showtime, seat: Seat) -> None:
        auditorium = self._auditorium_repo.get(showtime.auditorium_id)
        auditorium.release(showtime.showtime_id, seat)


class PaymentService:
    """
    Stub: simula pagamento. In un caso reale: integrazione con PSP.
    """
    def pay(self, order: Order) -> bool:
        return True


class TicketingService:
    def __init__(
        self,
        film_repo: FilmRepository,
        showtime_repo: ShowtimeRepository,
        auditorium_repo: AuditoriumRepository,
        order_repo: OrderRepository,
        ticket_repo: TicketRepository,
        notification_bus: Optional[InMemoryNotificationBus] = None,
    ):
        self._film_repo = film_repo
        self._showtime_repo = showtime_repo
        self._auditorium_repo = auditorium_repo
        self._order_repo = order_repo
        self._ticket_repo = ticket_repo
        self._availability = SeatAvailabilityService(auditorium_repo)
        self._payments = PaymentService()
        self._bus = notification_bus

    # Query methods (per CLI)
    def list_films(self):
        return self._film_repo.list()

    def list_showtimes(self, film_id: str):
        return self._showtime_repo.list_by_film(film_id)

    def get_showtime(self, showtime_id: str) -> Showtime:
        return self._showtime_repo.get(showtime_id)

    def get_auditorium(self, auditorium_id: str) -> Auditorium:
        return self._auditorium_repo.get(auditorium_id)

    # Business process
    def start_order(self, customer: Customer, showtime: Showtime, seat: Seat) -> Order:
        if not self._availability.is_any_seat_available(showtime):
            raise ValueError("No seats available for this showtime.")
        if not self.get_auditorium(showtime.auditorium_id).is_seat_available(showtime.showtime_id, seat):
            raise ValueError("Selected seat is not available.")
        # reserve first (holds the seat)
        self._availability.reserve_seat(showtime, seat)
        order = Order(order_id=new_id("order"), customer=customer, showtime=showtime, seat=seat)
        self._order_repo.add(order)
        return order

    def pay_order(self, order_id: str) -> Ticket:
        order = self._order_repo.get(order_id)
        if order.status != OrderStatus.CREATED:
            raise ValueError(f"Order status invalid: {order.status}")
        ok = self._payments.pay(order)
        if not ok:
            # release seat on failed payment
            self._availability.release_seat(order.showtime, order.seat)
            raise ValueError("Payment failed.")
        order.status = OrderStatus.PAID
        self._order_repo.update(order)
        ticket = self._generate_ticket(order)
        self._ticket_repo.add(ticket)
        return ticket

    def cancel_order(self, order_id: str) -> None:
        order = self._order_repo.get(order_id)
        if order.status == OrderStatus.CANCELLED:
            return
        order.status = OrderStatus.CANCELLED
        self._order_repo.update(order)
        # release seat
        self._availability.release_seat(order.showtime, order.seat)
        # publish availability (bonus)
        if self._bus:
            self._bus.publish_available(order.showtime.showtime_id)

    def subscribe_to_availability(self, showtime_id: str, email: str) -> None:
        if not self._bus:
            raise ValueError("Notification bus not configured.")
        self._bus.register(AvailabilitySubscription(showtime_id=showtime_id, customer_email=email))

    def _generate_ticket(self, order: Order) -> Ticket:
        auditorium = self._auditorium_repo.get(order.showtime.auditorium_id)
        payload = {
            "order_id": order.order_id,
            "customer": order.customer.name,
            "film": order.showtime.film.title,
            "starts_at": order.showtime.starts_at.isoformat(),
            "auditorium": auditorium.name,
            "seat": order.seat.code(),
            "price_eur": order.showtime.price_eur,
        }
        qr_payload = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        return Ticket(
            ticket_id=new_id("tkt"),
            order_id=order.order_id,
            customer_name=order.customer.name,
            film_title=order.showtime.film.title,
            starts_at=order.showtime.starts_at,
            auditorium_name=auditorium.name,
            seat_code=order.seat.code(),
            price_eur=order.showtime.price_eur,
            qr_payload=qr_payload,
        )
