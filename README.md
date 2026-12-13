# E-Commerce & Order Management Web API

Una Web API RESTful completamente **asincrona** progettata per gestire ad alte prestazioni piattaforme e-commerce e flussi d'ordine. L'applicazione sfrutta **FastAPI**, **SQLAlchemy** con driver asincrono per **PostgreSQL** e **Pydantic v2**.

## 🚀 Funzionalità Principali

- **Architettura Asincrona:** Gestione non bloccante delle richieste concorrenti per ottimizzare le operazioni su PostgreSQL.
- **Caching con Redis:** Riduzione dei tempi di risposta e del carico sul database salvando in memoria i dati richiesti più di frequente.
- **Coda Task e Invio Email:** Elaborazione in background tramite **Celery** e **Redis** per simulare l'invio di email alla conferma di un ordine.
- **Ispezione Email con Mailpit:** Cattura e visualizzazione delle email transazionali in locale tramite un'interfaccia web dedicata.
- **Sicurezza con JWT:** Autenticazione e protezione degli endpoint tramite JSON Web Tokens.
- **Aggiornamento Atomico dello Stock:** Controllo e scalatura in tempo reale delle giacenze all'interno di transazioni protette.
- **Validazione Dati (DTO):** Separazione e controllo rigoroso dei payload in ingresso e uscita grazie a Pydantic v2.
- **Orchestrazione Multi-Container:** Ambiente interamente configurato su **Docker** e **Docker Compose** (API, PostgreSQL, Redis, Worker Celery e Mailpit).

## 🛠 Stack Tecnologico

- **Framework:** FastAPI
- **Database e Migrazioni:** PostgreSQL, SQLAlchemy (Async), Alembic
- **Validazione:** Pydantic v2
- **Cache e Broker:** Redis
- **Worker Asincroni:** Celery
- **Test Email:** Mailpit
- **Suite di Test:** Pytest
- **Container:** Docker & Docker Compose

## 🏗 Struttura del Progetto

L'applicazione segue un'architettura modulare che separa chiaramente i router API, la logica di business, i modelli ORM, gli schemi di validazione e i task in background.
