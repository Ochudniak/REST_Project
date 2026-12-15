# REST_Project — system aukcyjny

Aplikacja do przeglądania i prowadzenia aukcji. Frontend w React komunikuje się z Django REST Framework przez REST API. PostgreSQL przechowuje dane aplikacji, a Keycloak obsługuje logowanie przez OpenID Connect.

## Funkcje

- Przeglądanie aukcji i filtrowanie według kategorii oraz statusu.
- Tworzenie aukcji, edycja przez właściciela oraz usuwanie zaplanowanych aukcji.
- Składanie ofert w czasie trwania aukcji i wyłanianie zwycięzcy.
- Logowanie, wylogowanie i podgląd danych konta w widoku **Mój profil**.

## Architektura

| Usługa | Technologia | Rola w środowisku lokalnym |
| --- | --- | --- |
| `frontend` | React, Vite, Nginx | Interfejs na [localhost:8080](http://localhost:8080) |
| `backend` | Python 3.12, Django REST Framework | API na [localhost:8001](http://localhost:8001/api/docs/) |
| `db` | PostgreSQL 17 | Baza aukcji, ofert i użytkowników Django w sieci Compose |
| `keycloak_data` | Keycloak 26.8.2 | Usługa tożsamości na [localhost:8081](http://localhost:8081/admin/) |

Konto z realmu `auction` loguje się przez klienta `auction-frontend`. Frontend wysyła token dostępu w nagłówku `Authorization: Bearer …`. Django weryfikuje token przy użyciu kluczy publicznych Keycloak pobieranych przez sieć Compose i stosuje reguły dostępu do poszczególnych zasobów.

Ścieżka `/profile` otwiera ekran Reacta, który pobiera dane przez `GET /api/auth/me/`. Po wylogowaniu Keycloak odsyła przeglądarkę na `/login`.

## Uruchomienie lokalne

Potrzebujesz Git oraz uruchomionego Docker Engine z Compose v2. Na Windowsie możesz użyć Docker Desktop. Node.js, npm i Bash są też potrzebne, jeśli uruchamiasz lokalny pipeline.

1. Sklonuj repozytorium i przejdź do katalogu z plikiem Compose.

   ```bash
   git clone https://github.com/Ochudniak/REST_Project.git
   cd REST_Project
   git switch feature/pipeline
   cd backend/auction_system
   ```

2. Utwórz plik `.env` obok `compose.yaml` i zastąp przykładowe wartości własnymi danymi lokalnymi.

   ```dotenv
   DJANGO_SECRET_KEY=<wlasny-klucz-django>
   POSTGRES_PASSWORD=<wlasne-haslo-postgresql>
   KEYCLOAK_ADMIN=<nazwa-administratora-keycloak>
   KEYCLOAK_ADMIN_PASSWORD=<wlasne-haslo-administratora>
   ```

   Plik `.env` oraz pełne eksporty Keycloak z działającej instancji przechowuj poza historią Git. Plik startowy realmu może być wersjonowany, jeśli zawiera wyłącznie konfigurację bez danych logowania i kluczy prywatnych.

3. Uruchom usługi i sprawdź ich stan.

   ```bash
   docker compose up -d --build
   docker compose ps
   ```

   Backend wykonuje migracje przy starcie. Logi możesz sprawdzić poleceniem `docker compose logs --tail 60 backend keycloak_data`.

4. Przygotuj realm według sekcji poniżej. Następnie w [panelu Keycloak](http://localhost:8081/admin/) zaloguj się administratorem z `.env`. W realmie `auction` dodaj konto w **Users** i ustaw mu hasło w **Credentials**. Na [stronie logowania](http://localhost:8080/login) kliknij **Zaloguj przez Keycloak** i użyj tego konta.

### Konfiguracja realmu

W konfiguracji z `--import-realm` usługa `keycloak_data` montuje plik `backend/auction_system/auction-realm.json` i importuje z niego realm przy pierwszym starcie na pustej bazie. Konta testowe zakłada się osobno. Jeśli realm już istnieje, Keycloak zachowuje jego bieżącą konfigurację z wolumenu.

Jeśli w używanej rewizji `compose.yaml` uruchamia Keycloak przez samo `start-dev`, skonfiguruj realm w panelu. Utwórz `auction` i publicznego klienta OpenID Connect `auction-frontend` z włączonym **Standard flow**, wyłączonym **Client authentication** i PKCE `S256`.

| Pole klienta | Wartość lokalna |
| --- | --- |
| Valid redirect URIs | `http://localhost:8080/`, `http://localhost:8080/login`, `http://localhost:8080/profile` |
| Valid post logout redirect URIs | `http://localhost:8080/login` |
| Web origins | `http://localhost:8080` |

Wolumeny `postgres_data` i `keycloak_data` przechowują odpowiednio dane aplikacji i konfigurację tożsamości między uruchomieniami. Aby zatrzymać usługi z zachowaniem danych, użyj `docker compose stop`.

## API

Dokumentacja jest dostępna lokalnie jako [Swagger UI](http://localhost:8001/api/docs/), [ReDoc](http://localhost:8001/api/redoc/) i [schemat OpenAPI](http://localhost:8001/api/schema/).

| Metoda i ścieżka | Zastosowanie |
| --- | --- |
| `GET /api/auth/me/` | Dane zalogowanego użytkownika |
| `GET /api/auctions/` | Lista aukcji z opcjonalnymi filtrami `category` i `status` |
| `POST /api/auctions/` | Utworzenie aukcji |
| `GET /api/auctions/{id}/` | Szczegóły aukcji |
| `PUT /api/auctions/{id}/`, `PATCH /api/auctions/{id}/`, `DELETE /api/auctions/{id}/` | Zarządzanie aukcją zgodnie z jej statusem i uprawnieniami |
| `GET /api/auctions/{id}/bids/`, `POST /api/auctions/{id}/bids/` | Lista i składanie ofert |

Aby sprawdzić logowanie, otwórz bezpośrednio `/api/auth/me/` na porcie `8001`. Żądanie bez tokenu powinno otrzymać `401`. Po zalogowaniu otwórz **Mój profil** na porcie `8080` i w zakładce **Network** odszukaj żądanie do tego samego endpointu ze statusem `200`.

## Testy i pipeline

Z katalogu `backend/auction_system` możesz uruchomić testy Django w kontenerze.

```bash
docker compose run --rm backend python manage.py test
```

W tym samym katalogu uruchom cały pipeline. Na Windowsie użyj **Git Bash**.

```bash
bash ./pipeline.sh
```

Skrypt buduje obrazy Compose, uruchamia testy Django, instaluje zależności frontendu przez `npm ci`, wykonuje lint i build, a następnie uruchamia usługi przez `docker compose up -d`. Błąd testów, lintu lub buildu zatrzymuje skrypt przed końcowym uruchomieniem usług.

GitHub Actions ma dwa osobne workflow. [Backend Tests](.github/workflows/backend-tests.yml) uruchamia testy Django z PostgreSQL po pushu na gałąź inną niż `main`. [Deploy Frontend](.github/workflows/deploy.yml) po pushu na `main` uruchamia testy, lint i build oraz publikuje statyczny frontend w GitHub Pages. Pełny zestaw aplikacji, bazy i Keycloak uruchamiasz lokalnie przez Compose.

## Układ repozytorium

| Katalog | Zawartość |
| --- | --- |
| [backend/auction_system](backend/auction_system/) | API Django, modele, migracje, testy, Compose i skrypt pipeline’u |
| [frontend](frontend/) | React, konfiguracja Vite oraz obraz Nginx |
| [.github/workflows](.github/workflows/) | Automatyzacja testów i publikacji frontendu |
| [docs](docs/) | Dodatkowa dokumentacja projektowa |
