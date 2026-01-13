from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from cinema_ticketing.domain.models import Auditorium, Customer, Film, Order, Showtime, Ticket


class FilmRepository:
    def list(self) -> List[Film]:
        raise NotImplementedError

    def get(self, film_id: str) -> Film:
        raise NotImplementedError


class ShowtimeRepository:
    def list_by_film(self, film_id: str) -> List[Showtime]:
        raise NotImplementedError

    def get(self, showtime_id: str) -> Showtime:
        raise NotImplementedError


class AuditoriumRepository:
    def get(self, auditorium_id: str) -> Auditorium:
        raise NotImplementedError


class OrderRepository:
    def add(self, order: Order) -> None:
        raise NotImplementedError

    def get(self, order_id: str) -> Order:
        raise NotImplementedError

    def update(self, order: Order) -> None:
        raise NotImplementedError

    def list(self) -> List[Order]:
        raise NotImplementedError


class TicketRepository:
    def add(self, ticket: Ticket) -> None:
        raise NotImplementedError

    def get_by_order(self, order_id: str) -> Optional[Ticket]:
        raise NotImplementedError


@dataclass
class InMemoryCatalog(FilmRepository, ShowtimeRepository, AuditoriumRepository):
    films: Dict[str, Film]
    showtimes: Dict[str, Showtime]
    auditoriums: Dict[str, Auditorium]

    def list(self) -> List[Film]:
        return list(self.films.values())

    def get(self, film_id: str) -> Film:
        return self.films[film_id]

    def list_by_film(self, film_id: str) -> List[Showtime]:
        return [s for s in self.showtimes.values() if s.film.film_id == film_id]

    def get_showtime(self, showtime_id: str) -> Showtime:
        return self.showtimes[showtime_id]

    # alias required by interface
    def get(self, _id: str):  # type: ignore[override]
        # Ambiguous among Film/Auditorium; caller should use specific repository in a real setup.
        raise NotImplementedError("Use dedicated repos; InMemoryCatalog is used via typed adapters.")


class InMemoryFilmRepository(FilmRepository):
    def __init__(self, catalog: InMemoryCatalog):
        self._catalog = catalog

    def list(self) -> List[Film]:
        return list(self._catalog.films.values())

    def get(self, film_id: str) -> Film:
        return self._catalog.films[film_id]


class InMemoryShowtimeRepository(ShowtimeRepository):
    def __init__(self, catalog: InMemoryCatalog):
        self._catalog = catalog

    def list_by_film(self, film_id: str) -> List[Showtime]:
        return [s for s in self._catalog.showtimes.values() if s.film.film_id == film_id]

    def get(self, showtime_id: str) -> Showtime:
        return self._catalog.showtimes[showtime_id]


class InMemoryAuditoriumRepository(AuditoriumRepository):
    def __init__(self, catalog: InMemoryCatalog):
        self._catalog = catalog

    def get(self, auditorium_id: str) -> Auditorium:
        return self._catalog.auditoriums[auditorium_id]


class InMemoryOrderRepository(OrderRepository):
    def __init__(self):
        self._orders: Dict[str, Order] = {}

    def add(self, order: Order) -> None:
        self._orders[order.order_id] = order

    def get(self, order_id: str) -> Order:
        return self._orders[order_id]

    def update(self, order: Order) -> None:
        self._orders[order.order_id] = order

    def list(self) -> List[Order]:
        return list(self._orders.values())


class InMemoryTicketRepository(TicketRepository):
    def __init__(self):
        self._tickets_by_order: Dict[str, Ticket] = {}

    def add(self, ticket: Ticket) -> None:
        self._tickets_by_order[ticket.order_id] = ticket

    def get_by_order(self, order_id: str) -> Optional[Ticket]:
        return self._tickets_by_order.get(order_id)
