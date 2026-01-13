from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from cinema_ticketing.domain.models import Customer, Film, Seat, Showtime, new_id
from cinema_ticketing.domain.services import TicketingService
from cinema_ticketing.infrastructure.notification import InMemoryNotificationBus
from cinema_ticketing.infrastructure.repositories import (
    InMemoryAuditoriumRepository,
    InMemoryCatalog,
    InMemoryFilmRepository,
    InMemoryOrderRepository,
    InMemoryShowtimeRepository,
    InMemoryTicketRepository,
)
from cinema_ticketing.domain.models import Auditorium


def seed_catalog() -> InMemoryCatalog:
    # Films
    f1 = Film(film_id="F001", title="Interstellar", duration_minutes=169)
    f2 = Film(film_id="F002", title="Inception", duration_minutes=148)

    # Auditoriums
    a1 = Auditorium(auditorium_id="A01", name="Sala 1", rows=5, seats_per_row=8)
    a2 = Auditorium(auditorium_id="A02", name="Sala 2", rows=4, seats_per_row=6)

    # Showtimes
    now = datetime.now().replace(second=0, microsecond=0)
    s1 = Showtime(showtime_id="S100", film=f1, auditorium_id=a1.auditorium_id, starts_at=now + timedelta(hours=2), price_eur=9.50)
    s2 = Showtime(showtime_id="S101", film=f1, auditorium_id=a1.auditorium_id, starts_at=now + timedelta(days=1, hours=1), price_eur=9.50)
    s3 = Showtime(showtime_id="S200", film=f2, auditorium_id=a2.auditorium_id, starts_at=now + timedelta(hours=3), price_eur=8.50)

    return InMemoryCatalog(
        films={f1.film_id: f1, f2.film_id: f2},
        showtimes={s1.showtime_id: s1, s2.showtime_id: s2, s3.showtime_id: s3},
        auditoriums={a1.auditorium_id: a1, a2.auditorium_id: a2},
    )


def prompt(text: str) -> str:
    return input(text).strip()


def choose_int(text: str, min_v: int, max_v: int) -> int:
    while True:
        try:
            v = int(prompt(text))
            if min_v <= v <= max_v:
                return v
        except ValueError:
            pass
        print(f"Inserisci un numero tra {min_v} e {max_v}.")


def main() -> None:
    catalog = seed_catalog()

    film_repo = InMemoryFilmRepository(catalog)
    show_repo = InMemoryShowtimeRepository(catalog)
    aud_repo = InMemoryAuditoriumRepository(catalog)
    order_repo = InMemoryOrderRepository()
    ticket_repo = InMemoryTicketRepository()

    bus = InMemoryNotificationBus()
    bus.add_handler(lambda sub: print(f"\n[NOTIFICA] Posti disponibili per lo spettacolo {sub.showtime_id}. Avviso inviato a {sub.customer_email}\n"))

    service = TicketingService(
        film_repo=film_repo,
        showtime_repo=show_repo,
        auditorium_repo=aud_repo,
        order_repo=order_repo,
        ticket_repo=ticket_repo,
        notification_bus=bus,
    )

    print("=== Cinema Ticketing (CLI) ===\n")

    name = prompt("Nome cliente: ")
    email = prompt("Email: ")
    customer = Customer(customer_id=new_id("cust"), name=name, email=email)

    # 1) scelta film
    films = service.list_films()
    print("\nFilm disponibili:")
    for idx, f in enumerate(films, start=1):
        print(f" {idx}. {f.title} ({f.duration_minutes} min) [{f.film_id}]")
    f_idx = choose_int("Seleziona film (numero): ", 1, len(films))
    film = films[f_idx - 1]

    # 2) scelta spettacolo
    showtimes = service.list_showtimes(film.film_id)
    if not showtimes:
        print("Nessuno spettacolo disponibile per questo film.")
        return

    print("\nSpettacoli disponibili:")
    for idx, s in enumerate(showtimes, start=1):
        aud = service.get_auditorium(s.auditorium_id)
        print(f" {idx}. {s.starts_at.strftime('%Y-%m-%d %H:%M')} – {aud.name} – EUR {s.price_eur:.2f} [{s.showtime_id}]")
    s_idx = choose_int("Seleziona spettacolo (numero): ", 1, len(showtimes))
    showtime = showtimes[s_idx - 1]

    # 3) verifica disponibilità e selezione posto
    auditorium = service.get_auditorium(showtime.auditorium_id)
    # se nessun posto, caso non disponibilità
    from cinema_ticketing.domain.services import SeatAvailabilityService
    availability = SeatAvailabilityService(aud_repo)
    if not availability.is_any_seat_available(showtime):
        print("\nNessun posto disponibile per data/orario selezionato.")
        sub = prompt("Vuoi ricevere notifica quando si libera un posto? (s/n): ").lower()
        if sub == "s":
            service.subscribe_to_availability(showtime.showtime_id, customer.email)
            print("Iscrizione registrata. (Bonus: notifica simulata su cancellazione ordine.)")
        return

    available = availability.list_available_seats(showtime, limit=10)
    print("\nEsempio posti disponibili (prime 10): " + ", ".join(s.code() for s in available))
    print(f"Sala: {auditorium.name} | Layout: {auditorium.rows} righe x {auditorium.seats_per_row} posti")

    row = choose_int(f"Seleziona riga (1..{auditorium.rows}): ", 1, auditorium.rows)
    number = choose_int(f"Seleziona posto (1..{auditorium.seats_per_row}): ", 1, auditorium.seats_per_row)
    seat = Seat(row=row, number=number)

    # 4) creazione ordine + conferma
    try:
        order = service.start_order(customer, showtime, seat)
    except ValueError as e:
        print(f"\nImpossibile creare ordine: {e}")
        sub = prompt("Vuoi ricevere notifica quando si libera un posto? (s/n): ").lower()
        if sub == "s":
            service.subscribe_to_availability(showtime.showtime_id, customer.email)
            print("Iscrizione registrata.")
        return

    print(f"\nOrdine creato: {order.order_id} | Posto: {seat.code()} | Totale: EUR {showtime.price_eur:.2f}")
    confirm = prompt("Confermi pagamento? (s/n): ").lower()
    if confirm != "s":
        service.cancel_order(order.order_id)
        print("Ordine cancellato.")
        return

    # 5) pagamento + emissione ticket
    try:
        ticket = service.pay_order(order.order_id)
    except ValueError as e:
        print(f"Pagamento fallito: {e}")
        return

    print("\n=== BIGLIETTO EMESSO ===")
    print(f"Ticket ID: {ticket.ticket_id}")
    print(f"Film: {ticket.film_title}")
    print(f"Quando: {ticket.starts_at.strftime('%Y-%m-%d %H:%M')}")
    print(f"Dove: {ticket.auditorium_name}")
    print(f"Posto: {ticket.seat_code}")
    print(f"Prezzo: EUR {ticket.price_eur:.2f}")
    print(f"QR Payload (base64): {ticket.qr_payload[:40]}...")

    # Bonus: comando per simulare rilascio posti e notifica
    print("\n(Extra) Vuoi simulare una cancellazione per far scattare una notifica? (s/n): ", end="")
    if prompt("").lower() == "s":
        # crea e cancella un ordine fittizio sullo stesso showtime
        fake_customer = Customer(customer_id=new_id("cust"), name="Fake", email="fake@example.com")
        fake_seat = next(iter(availability.list_available_seats(showtime, limit=1)))
        fake_order = service.start_order(fake_customer, showtime, fake_seat)
        service.cancel_order(fake_order.order_id)
        print("Simulazione completata.")


if __name__ == "__main__":
    main()
