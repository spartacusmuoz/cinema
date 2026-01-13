# Cinema Ticketing (CLI) – Esercitazione Modellazione del Software

Questo progetto implementa una semplice applicazione **Python** per l’acquisto di un biglietto cinema da **linea di comando**, coerente con i diagrammi richiesti (UML, BPMN, C4).

## Requisiti
- Python 3.10+ (consigliato 3.11+)

Dipendenze opzionali (solo se vuoi provare l’API REST di esempio):
- fastapi
- uvicorn

Installazione (opzionale):
```bash
pip install -r requirements.txt
```

## Esecuzione (CLI)
Da terminale nella root del progetto:
```bash
python main.py
```

Esempio di flusso:
1. scegli film/spettacolo (data/ora)
2. verifica disponibilità
3. seleziona posto
4. conferma acquisto
5. ricevi ticket (codice/QR fittizio)

### Caso “posti non disponibili” e notifica asincrona (bonus)
Se uno spettacolo risulta pieno, puoi chiedere di essere messo in lista di notifica:
- il sistema registra una **Subscription** e simula una notifica asincrona quando si libera un posto (es. cancellazione di un ordine o “rilascio” manuale da CLI).

## Diagrammi (PlantUML / BPMN)
Cartella `diagrams/`:
- `uml/usecase.puml`
- `uml/component.puml`
- `uml/deployment.puml`
- `uml/class.puml`
- `c4/context.puml`
- `c4/container.puml`
- `c4/component.puml`
- `bpmn/ticket_purchase.bpmn`

### Render diagrammi
Per i file `.puml`:
- con PlantUML (CLI) oppure estensione PlantUML in VS Code.

Per il BPMN:
- apri `diagrams/bpmn/ticket_purchase.bpmn` su https://bpmn.io

## Struttura progetto
```
cinema-ticketing/
  main.py
  requirements.txt
  cinema_ticketing/
    __init__.py
    domain/
      __init__.py
      models.py
      services.py
    infrastructure/
      __init__.py
      repositories.py
      notification.py
  diagrams/
    uml/...
    c4/...
    bpmn/...
```

## Note di modellazione
- Il **Domain Model** (classi `Film`, `Showtime`, `Auditorium`, `Seat`, `Order`, `Ticket`, `Customer`) riflette il **Class Diagram**.
- I **Services** (`TicketingService`, `SeatAvailabilityService`, `PaymentService`, `NotificationService`) riflettono i **Component Diagram** e i container C4.
- La persistenza è implementata in memoria (repository in `infrastructure/`), ma l’interfaccia è pensata per essere sostituibile con MySQL.

## (Opzionale) Avvio API REST (bozza)
Questo progetto include solo la struttura di back-end nei diagrammi; l’implementazione REST è volutamente minimale.
Puoi aggiungere un modulo `api/` con FastAPI, oppure estendere il progetto.

## Licenza
Uso didattico.
