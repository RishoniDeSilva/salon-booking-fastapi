# Walkthrough: a salon booking app with FastAPI, Postgres and Next.js

The project is a **monorepo**: one git repo with two apps.

| Part | Steps | App | Folder |
| --- | --- | --- | --- |
| 1 | 0–14 | The API (FastAPI + Postgres) | `apps/api` |
| 2 | 15–19 | The monorepo and the web app (Next.js) | the repo root and `apps/web` |

**In Part 1, every path is inside `apps/api`.** For example, `app/config.py` means
`apps/api/app/config.py`. Run every `uv ...` command from `apps/api`:

```bash
cd ~/Projects/fastapi-salon-api/apps/api
```

Run `docker compose ...` and `pnpm ...` commands from the repo root (`~/Projects/fastapi-salon-api`).

This guide goes through the app one step at a time. Each step has:

- **What** – the idea in one or two lines
- **Where** – the file to open
- **How it works** – the important code
- **Laravel** – the closest thing in Laravel, if it helps
- **Try it** – a command to run and what you should see

Do the steps in order. Each one uses the ones before it.

---

## Step 0 – What we are building

One salon. It offers **services** (for example "Haircut, 60 minutes, 2500.00").
A customer asks: *"When can I get a haircut on Monday?"* The API answers with **free times**.
The customer picks one and makes a **booking**. Two bookings can never overlap.

Rules the app follows:

| Rule | Where it lives |
| --- | --- |
| The salon is open 09:00–18:00, closed on Sunday | `app/config.py` (settings) |
| Start times are every 15 minutes | `app/config.py` |
| The whole service must end by closing time | `app/scheduling.py` |
| A time in the past cannot be booked | `app/scheduling.py` |
| Two `booked` bookings cannot overlap | `app/scheduling.py` **and** the database |
| A cancelled booking frees its time again | both of the above ignore cancelled rows |

The files:

```
fastapi-salon-api/                    the repo root
├── package.json            commands for the whole repo (pnpm dev …)  (Step 15)
├── pnpm-workspace.yaml     says apps/* are workspace packages        (Step 15)
├── docker-compose.yml      Postgres in Docker                        (Step 2)
├── docker/create-test-db.sql
└── apps/
    ├── api/                the FastAPI app (Part 1)
    │   ├── pyproject.toml      packages and settings for tools       (Step 1)
    │   ├── .env.example        settings you can change               (Step 3)
    │   ├── app/
    │   │   ├── config.py       reads the settings                    (Step 3)
    │   │   ├── database.py     connection to Postgres                (Step 4)
    │   │   ├── models.py       the tables, as Python classes         (Step 5)
    │   │   ├── schemas.py      the JSON shapes in and out            (Step 7)
    │   │   ├── scheduling.py   free-time logic, no database          (Step 8)
    │   │   ├── availability.py loads bookings, calls scheduling.py   (Step 9)
    │   │   ├── routers/
    │   │   │   ├── services.py /services endpoints                   (Step 10)
    │   │   │   ├── bookings.py /bookings endpoints                   (Step 11)
    │   │   │   └── salon.py    /salon: opening hours and time zone   (Step 16)
    │   │   └── main.py         creates the app                       (Step 12)
    │   ├── alembic.ini         migration settings                    (Step 6)
    │   ├── migrations/         migration files                       (Step 6)
    │   ├── tests/              pytest tests                          (Step 13)
    │   ├── scripts/export_openapi.py  writes openapi.json            (Step 16)
    │   ├── openapi.json        the API contract, made from the code  (Step 16)
    │   └── package.json        only gives pnpm the API's commands    (Step 15)
    └── web/                the Next.js app (Part 2)
        └── src/
            ├── api/            calls the API, typed from openapi.json (Steps 16–17)
            ├── lib/            date and time helpers                 (Step 19)
            └── app/            pages and Server Actions              (Steps 18–19)
```

---

## Step 1 – The project and its packages

**What.** `uv` makes the project, installs packages and runs commands inside the project's own Python.

**Where.** `pyproject.toml`, `uv.lock`, `.python-version`

**How it works.**

```toml
dependencies = [
    "alembic>=1.20.1",            # database migrations
    "fastapi[standard]>=0.168.5", # the web framework + uvicorn server + the `fastapi` command
    "psycopg[binary]>=3.3.11",    # the Postgres driver
    "pydantic-settings>=2.16.4",  # reads settings from .env
    "sqlalchemy>=2",              # talks to the database with Python classes
]
```

- `uv add <package>` adds a line here and installs it.
- `uv.lock` pins the exact version of every package, so every machine installs the same ones.
- `.venv/` is the project's own Python and packages. Never commit it.
- `uv run <command>` runs a command with that Python. You never need to "activate" anything.
- `.python-version` says 3.14. uv uses it.

The `[tool.pytest.ini_options]` part sets `pythonpath = ["."]`, so tests can `import app...`.

**Laravel.** `pyproject.toml` ≈ `composer.json`, `uv.lock` ≈ `composer.lock`, `.venv/` ≈ `vendor/`,
`uv run` ≈ `vendor/bin/...`.

**Try it.**

```bash
cd ~/Projects/fastapi-salon-api/apps/api
uv sync
uv run python -c "import fastapi, sqlalchemy; print(fastapi.__version__, sqlalchemy.__version__)"
```

You should see two version numbers, like `0.168.5 2.1.10`.

---

## Step 2 – Postgres in Docker

**What.** Postgres runs in a container, so you install nothing on your Mac. The data lives in a Docker volume, so it stays when the container stops.

**Where.** `docker-compose.yml`, `docker/create-test-db.sql`

**How it works.**

```yaml
ports:
  - "5433:5432"                                  # your Mac's port 5433 -> port 5432 inside the container
volumes:
  - salon-db-data:/var/lib/postgresql            # the data folder is a named volume
  - ./docker/create-test-db.sql:/docker-entrypoint-initdb.d/create-test-db.sql:ro
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U salon -d salon"]
```

- **Port 5433** on your Mac, so it can never clash with another Postgres on 5432.
- **The volume** keeps the data. `docker compose down` keeps it. `docker compose down -v` deletes it.
- **`/docker-entrypoint-initdb.d/`**: the Postgres image runs the SQL files in this folder **once**, the first time the volume is empty. Ours makes a second database, `salon_test`, for the tests.
- **The healthcheck** lets `docker compose up --wait` wait until Postgres is ready.
- Postgres 18 keeps its data in `/var/lib/postgresql/18/docker`, so we mount the volume on `/var/lib/postgresql`. Older guides mount `/var/lib/postgresql/data`. That is the path for version 17 and older.

**Try it.**

```bash
docker compose up -d --wait
docker exec salon-api-db psql -U salon -d salon -c '\l'
docker exec salon-api-db psql -U salon -d salon -c 'show data_directory'
```

You should see both `salon` and `salon_test` in the list, and the data folder `/var/lib/postgresql/18/docker`.

Later, after Step 12, try `docker compose down` and then `docker compose up -d --wait`. The container is new, but your services and bookings are still there, because they live in the volume.

---

## Step 3 – Settings

**What.** One class holds every setting. Each field can be changed from an environment variable or a `.env` file.

**Where.** `app/config.py`, `.env.example`

**How it works.**

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://salon:salon@localhost:5433/salon"
    salon_timezone: str = "Asia/Colombo"
    opening_time: time = time(9, 0)
    closing_time: time = time(18, 0)
    closed_weekdays: list[int] = [6]  # Monday is 0, Sunday is 6
    slot_minutes: int = 15


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- The field `opening_time` is read from `OPENING_TIME` (case does not matter).
- Order: a real environment variable wins, then `.env`, then the default in the code.
- **Pydantic turns the text into the right type.** `OPENING_TIME=09:00` becomes a `time`. `CLOSED_WEEKDAYS=[6]` becomes a `list[int]`. A wrong value stops the app at start-up with a clear error.
- `@lru_cache` makes `get_settings()` build the object once and return the same one every time.
- `postgresql+psycopg://` tells SQLAlchemy to use the psycopg driver.

**Laravel.** Like `config/*.php` with `env('...')`, but the types are checked.

**Try it.**

```bash
cd ~/Projects/fastapi-salon-api/apps/api
cp .env.example .env
uv run python -c "from app.config import get_settings; s = get_settings(); print(s.opening_time, s.closed_weekdays)"
```

You should see `09:00:00 [6]`. Change `OPENING_TIME=10:00` and `CLOSED_WEEKDAYS=[5,6]` in `.env` and run it again: you should see `10:00:00 [5, 6]`. Then try an environment variable, which wins over `.env`:

```bash
OPENING_TIME=11:30 uv run python -c "from app.config import get_settings; print(get_settings().opening_time)"
```

Change `.env` back after. The tests in Step 13 read it too, and they expect the default hours.

---

## Step 4 – Connecting to the database

**What.** An **engine** holds a pool of connections. A **session** is one unit of work: you add and change objects, then `commit()`. Each request gets its own session.

**Where.** `app/database.py`

**How it works.**

```python
def make_engine(url: str) -> Engine:
    timezone = get_settings().salon_timezone
    return create_engine(
        url,
        connect_args={"options": f"-c timezone={timezone}"},
        pool_pre_ping=True,
    )


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(engine)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
```

- **`-c timezone=Asia/Colombo`**: Postgres always **stores** `timestamptz` as UTC. It **sends it back** in the session's time zone. With this option the API returns `10:00:00+05:30` instead of `04:30:00+00:00`. Both are the same moment; the first is easier to read.
- **`pool_pre_ping=True`**: before a pooled connection is used, SQLAlchemy checks it is still alive. Step 14 shows the bug this fixes.
- **`get_db` uses `yield`.** FastAPI runs the code before `yield`, gives the session to the endpoint, and closes the session (`with` block ends) when the request is done.

**Laravel.** Laravel's `DB` connection is set up for you. Here you build it yourself in a few lines.

---

## Step 5 – Models: the tables as Python classes

**What.** Each class is one table. Each typed attribute is one column.

**Where.** `app/models.py`

**How it works.**

```python
class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    duration_minutes: Mapped[int]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
```

- `Mapped[int]` means "a column that is never NULL". `Mapped[int | None]` would allow NULL.
- `Numeric(10, 2)` with `Decimal`: exact money. A `float` would give rounding errors like `0.1 + 0.2 = 0.30000000000000004`.
- `DateTime(timezone=True)` is Postgres `timestamptz`. Always use it for real moments in time.
- `Booking` has two `CheckConstraint`s: `ends_at > starts_at`, and status must be `booked` or `cancelled`. The database refuses bad rows even if the Python code has a bug.
- The overlap rule is **not** in this file. It is in the migration (next step), because SQLAlchemy models can't express it simply.

**Laravel.** Like an Eloquent model, with one big difference: Eloquent reads the columns from the table. SQLAlchemy declares them in the class. That is how Alembic can compare the class with the table (next step).

---

## Step 6 – Migrations with Alembic

**What.** A migration is a Python file that changes the database. Alembic records which ones have run.

**Where.** `alembic.ini`, `migrations/env.py`, `migrations/versions/a8018f803142_create_services_and_bookings.py`

**How it works.**

1. `migrations/env.py` gives Alembic two things: the models (`target_metadata = Base.metadata`) and the database URL (from `get_settings()`).
2. `alembic revision --autogenerate -m "..."` compares the models with the real database and **writes** a migration with the difference. This made both `create_table` calls.
3. I then added **by hand** the rule that stops double bookings:

```sql
ALTER TABLE bookings
ADD CONSTRAINT bookings_no_overlap
EXCLUDE USING gist (tstzrange(starts_at, ends_at, '[)') WITH &&)
WHERE (status = 'booked')
```

Read it like this:

| Part | Meaning |
| --- | --- |
| `tstzrange(starts_at, ends_at, '[)')` | turn each row into a time range; `[)` = start included, end not included |
| `WITH &&` | `&&` means "overlaps" |
| `EXCLUDE` | no two rows may have ranges that overlap |
| `WHERE (status = 'booked')` | only check booked rows; cancelled rows don't block anything |
| `USING gist` | the index type that can answer "overlaps" fast |

Because the end is not included, 09:00–10:00 and 10:00–11:00 do **not** overlap. Back-to-back bookings work.

4. `alembic upgrade head` runs every migration that has not run yet.
5. `alembic check` says if the models and the database differ. It should say *No new upgrade operations detected*.

**Laravel.** `alembic upgrade head` ≈ `php artisan migrate`. Laravel has no autogenerate: there you write migrations by hand.

**Try it.**

```bash
uv run alembic upgrade head
docker exec salon-api-db psql -U salon -d salon -c '\d bookings'
uv run alembic check
```

In `\d bookings` look for the line `"bookings_no_overlap" EXCLUDE USING gist ...`.

---

## Step 7 – Schemas: the JSON going in and out

**What.** Pydantic classes describe the JSON a client may send, and the JSON the API sends back. FastAPI checks every request against them.

**Where.** `app/schemas.py`

**How it works.**

```python
class ServiceCreate(BaseModel):            # what a client sends
    name: str = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(gt=0, le=480)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class BookingCreate(BaseModel):
    service_id: int
    customer_name: str = Field(min_length=1, max_length=100)
    customer_phone: str = Field(min_length=6, max_length=30)
    starts_at: AwareDatetime               # must include an offset, like +05:30


class BookingRead(BaseModel):              # what the API sends back
    model_config = ConfigDict(from_attributes=True)
    ...
    status: Literal["booked", "cancelled"]
```

- **Two classes per thing.** `...Create` is what comes in. `...Read` is what goes out. If a client sends an `id` or a `status`, Pydantic ignores it, because those fields are not in `...Create`. And the API never sends a column you did not list in `...Read`.
- **Bad input gets a 422** with a list that says which field is wrong and why. You write no code for this.
- **`AwareDatetime`** refuses `2027-01-04T10:00:00` with no offset. Without an offset nobody knows which 10:00 is meant.
- **`from_attributes=True`** lets Pydantic read a SQLAlchemy object (`booking.id`), not only a dict.
- **Prices come back as text**: `"price": "2500.00"`. Pydantic sends `Decimal` as a string, so no client turns it into an inexact float.
- The schemas are also used to build the docs page at `/docs`.

**Laravel.** `...Create` ≈ a FormRequest with `rules()`. `...Read` ≈ an API Resource.

---

## Step 8 – The free-time logic (pure function)

**What.** One function works out the free start times. It does **not** touch the database. You give it values; it gives back a list. This makes it easy to test.

**Where.** `app/scheduling.py`

**How it works.**

```python
def free_start_times(day, duration, busy, settings, now) -> list[datetime]:
    if day.weekday() in settings.closed_weekdays:
        return []

    tz = ZoneInfo(settings.salon_timezone)
    opens_at = datetime.combine(day, settings.opening_time, tzinfo=tz)
    closes_at = datetime.combine(day, settings.closing_time, tzinfo=tz)
    step = timedelta(minutes=settings.slot_minutes)

    free = []
    start = opens_at
    while start + duration <= closes_at:            # the whole service must fit
        end = start + duration
        overlaps = any(start < busy_end and busy_start < end for busy_start, busy_end in busy)
        if start > now and not overlaps:            # not in the past, not overlapping
            free.append(start)
        start += step
    return free
```

**The overlap test** is the key line. Two ranges A and B overlap when
**A starts before B ends, and B starts before A ends**:

```
busy:      10:00 ██████████ 11:00
09:00–10:00 ██████████                     start < busy_end ✓  busy_start < end ✗ → no overlap ✓ free
09:15–10:15    ██████████                  ✓ and ✓ → overlap ✗
11:00–12:00                ██████████      start < busy_end ✗ → no overlap ✓ free
```

It uses `<`, not `<=`. That is the same "end not included" rule as `[)` in the database.

**Time zones.** `datetime.combine(day, 09:00, tzinfo=Colombo)` means 09:00 **in Colombo**. Busy times come from Postgres. Python compares datetimes with different offsets as real moments, so 04:30 UTC equals 10:00 Colombo.

**Laravel.** Like a plain PHP class with no Eloquent calls inside.

**Try it.**

```bash
uv run pytest tests/test_scheduling.py -v
```

Six tests pass. Read `test_busy_period_blocks_overlaps_but_allows_back_to_back` next to the drawing above.

---

## Step 9 – Loading bookings for that day

**What.** A small function loads the day's booked times from Postgres and passes them to the pure function.

**Where.** `app/availability.py`

**How it works.**

```python
def find_free_times(db, service, day, settings) -> list[datetime]:
    day_start, day_end = salon_day(day, settings)    # midnight to midnight in Colombo
    rows = db.execute(
        select(Booking.starts_at, Booking.ends_at).where(
            Booking.status == "booked",
            Booking.starts_at < day_end,
            Booking.ends_at > day_start,
        )
    ).all()
    busy = [(row.starts_at, row.ends_at) for row in rows]
    return free_start_times(day=day, duration=..., busy=busy, settings=settings, now=datetime.now(UTC))
```

- `select(...).where(...)` is SQLAlchemy 2's way to build a query. It becomes `SELECT starts_at, ends_at FROM bookings WHERE ...`.
- The `where` uses the same overlap rule as Step 8, for "bookings that touch this day".
- **Why a separate file?** Two endpoints need it: `GET /services/{id}/free-times` and `POST /bookings`. Both call this one function. So the list a customer sees and the rule used when they book are always the same.

---

## Step 10 – Routers and dependencies (the services endpoints)

**What.** A router is a group of endpoints. Each endpoint is a normal Python function. FastAPI reads the function's parameters to know what to give it.

**Where.** `app/routers/services.py`

**How it works.**

```python
router = APIRouter(prefix="/services", tags=["services"])

Db = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.post("", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def create_service(payload: ServiceCreate, db: Db) -> Service:
    service = Service(**payload.model_dump())
    db.add(service)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if isinstance(exc.orig, UniqueViolation):
            raise HTTPException(status.HTTP_409_CONFLICT, "A service with this name already exists") from exc
        raise
    db.refresh(service)
    return service


@router.get("/{service_id}/free-times", response_model=FreeTimesRead)
def get_free_times(service_id: int, day: date, db: Db, settings: AppSettings) -> FreeTimesRead:
    ...
```

How FastAPI fills each parameter:

| Parameter | FastAPI sees | It takes the value from |
| --- | --- | --- |
| `payload: ServiceCreate` | a Pydantic class | the JSON body, checked |
| `service_id: int` | a name in the path `{service_id}` | the URL path, turned into `int` |
| `day: date` | a simple type not in the path | the query string `?day=2027-01-04` |
| `db: Db` | `Depends(get_db)` | calls `get_db()` for this request |

- **`Depends`** is how FastAPI does dependency injection. `Annotated[...]` lets you write it once (`Db`) and reuse it.
- **`response_model=ServiceRead`**: the function returns a SQLAlchemy `Service`. FastAPI turns it into `ServiceRead` JSON.
- **`raise HTTPException(404, ...)`** stops the request and sends `{"detail": "..."}` with that status.
- **The duplicate-name check uses the database.** The `unique` column makes Postgres refuse it. We catch that one error type (`UniqueViolation`) and turn it into a 409. Any other error goes up as a 500, so we never hide a real bug.
- **`db.refresh(service)`** reads the saved row back from the database. After `commit()`, SQLAlchemy forgets the object's values (it "expires" them). `refresh` loads them again in one query, including values Postgres filled in, like `created_at`.
- These are `def`, not `async def`. FastAPI runs plain `def` endpoints in a thread pool, so a slow query does not block other requests. Async SQLAlchemy is a possible next step (see *Ideas to build next* at the end), not needed here.

**Laravel.** The router ≈ `routes/api.php` + a controller. `Depends` ≈ the service container injecting into a controller method. `HTTPException` ≈ `abort(404)`.

---

## Step 11 – Bookings and the double-booking problem

**What.** Booking has two layers of protection. The app checks first. If two requests both pass that check, the database decides.

**Where.** `app/routers/bookings.py`

**How it works.**

```python
@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
def create_booking(payload: BookingCreate, db: Db, settings: AppSettings) -> Booking:
    service = db.get(Service, payload.service_id)
    if service is None:
        raise HTTPException(404, "Service not found")

    # Layer 1: only a listed free time can be booked.
    day = payload.starts_at.astimezone(ZoneInfo(settings.salon_timezone)).date()
    if payload.starts_at not in find_free_times(db, service, day, settings):
        raise HTTPException(409, "This time is not free. ...")

    booking = Booking(
        ...,
        starts_at=payload.starts_at,
        ends_at=payload.starts_at + timedelta(minutes=service.duration_minutes),
    )
    db.add(booking)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Layer 2: the database constraint from Step 6.
        if isinstance(exc.orig, ExclusionViolation):
            raise HTTPException(409, "This time was just booked by someone else.") from exc
        raise
```

- **Layer 1, the app check**, gives clear errors: off-grid times (10:07), times after closing, times in the past, and overlaps all get a 409.
- **The server works out `ends_at`.** The client only sends a start. A client can never make a booking longer or shorter than the service.
- **Why Layer 1 is not enough.** Two customers press "Book" at the same moment:

```
Request A: check 14:00 → free ✓ ──────────────── insert → saved
Request B:     check 14:00 → free ✓ ──────────────── insert → ???
```

  Both checks ran before either insert. Without Layer 2, both are saved: a double booking.
- **Layer 2, the exclusion constraint**, runs inside Postgres when the row is saved. Postgres lets one in and refuses the other with `ExclusionViolation`. We turn that into a 409.
- **Cancel** sets `status = "cancelled"`. The row stays (history), but both layers ignore it, so the time is free again. Cancelling twice is fine and returns 200.
- **`GET /bookings?day=...`** lists bookings that **start** on that day, in Colombo time.

**Try it** (after Step 12 starts the server): send 10 bookings for the same time at once.

```bash
seq 1 10 | xargs -P 10 -I{} curl -s -o /dev/null -w '%{http_code}\n' \
  -X POST localhost:8000/bookings -H 'content-type: application/json' \
  -d '{"service_id":1,"customer_name":"Racer {}","customer_phone":"0770000000","starts_at":"2027-01-05T14:00:00+05:30"}' \
  | sort | uniq -c
```

You should see `1 201` and `9 409`. (Change the date to a future day the salon is open.)

When I ran this, Layer 1 stopped all nine. The requests did not arrive at exactly the same moment. Layer 2 is there for the case when they do. You can't make that happen on purpose with curl, so `test_race_between_check_and_insert_returns_409` (Step 13) proves Layer 2 instead.

---

## Step 12 – The app, and running it

**What.** `main.py` makes the FastAPI app and adds the routers.

**Where.** `app/main.py`

```python
app = FastAPI(title="Salon API", summary="Services, free times and bookings for one salon.")
app.include_router(salon_router)
app.include_router(services_router)
app.include_router(bookings_router)
```

**Try it.**

```bash
cd ~/Projects/fastapi-salon-api/apps/api
uv run fastapi dev app/main.py
```

(From the repo root, `pnpm --filter api dev` runs the same command. Step 15 explains this.)

`fastapi dev` restarts the server when you save a file. Open **http://localhost:8000/docs**. Every endpoint is listed with its fields, made from your schemas. Click an endpoint, then **Try it out**.

In a second terminal, do the full flow with curl (use a future day the salon is open). On an empty database the two services get ids 1 and 2. If yours are different, use the ids the API sends back. Postgres never gives an id out twice, even after a failed insert or a rollback.

```bash
# 1. Add two services
curl -s -X POST localhost:8000/services -H 'content-type: application/json' \
  -d '{"name":"Haircut","duration_minutes":60,"price":"2500.00"}'
curl -s -X POST localhost:8000/services -H 'content-type: application/json' \
  -d '{"name":"Manicure","duration_minutes":45,"price":"1800.00"}'

# 2. Free times for a haircut: 33 times, 09:00 to 17:00
curl -s "localhost:8000/services/1/free-times?day=2027-01-04"

# 3. Book 10:00
curl -s -X POST localhost:8000/bookings -H 'content-type: application/json' \
  -d '{"service_id":1,"customer_name":"Nadee","customer_phone":"0771234567","starts_at":"2027-01-04T10:00:00+05:30"}'

# 4. A manicure at 10:30 overlaps → 409
curl -s -X POST localhost:8000/bookings -H 'content-type: application/json' \
  -d '{"service_id":2,"customer_name":"Kasun","customer_phone":"0777654321","starts_at":"2027-01-04T10:30:00+05:30"}'

# 5. Free times again: 09:15 to 10:45 are gone, 09:00 and 11:00 are still free
curl -s "localhost:8000/services/1/free-times?day=2027-01-04"

# 6. Cancel, and 10:00 is free again
curl -s -X POST localhost:8000/bookings/1/cancel
```

**Laravel.** `fastapi dev` ≈ `php artisan serve`. `/docs` is like having Swagger set up for you.

---

## Step 13 – Tests

**What.** 27 tests in four files. They run against a **real Postgres** test database, built with the real migrations.

**Where.** `tests/conftest.py`, `tests/test_scheduling.py`, `tests/test_services_api.py`, `tests/test_bookings_api.py`, `tests/test_salon_api.py`

**How it works.** `conftest.py` has the **fixtures**. A fixture is a function pytest runs to prepare something; a test asks for it by naming it as a parameter.

| Fixture | What it does | Runs |
| --- | --- | --- |
| `engine` | runs `alembic upgrade head` on `salon_test`, makes an engine | once per test run |
| `db` | empties both tables (`TRUNCATE ... RESTART IDENTITY`), gives a session | before every test |
| `client` | a `TestClient` that sends requests to the app without a real server | every API test |
| `open_day` | a day at least 2 days ahead when the salon is open | when a test needs a date |

The key line is in `client`:

```python
app.dependency_overrides[get_db] = lambda: db
```

Every endpoint that asks for `Depends(get_db)` now gets the **test** session. This is why `Depends` is useful: tests can swap any dependency.

The tests use the same settings as the app, including `.env`. If you change the opening hours there, some tests will fail, because they expect 09:00–18:00.

**Why not SQLite for tests?** SQLite has no exclusion constraints. A test on SQLite would pass even if the double-booking guard were broken.

Three kinds of test:

1. **Pure tests** (`test_scheduling.py`): call `free_start_times` with plain values. No database. Fast.
2. **API tests**: send real HTTP requests through `TestClient` and check status codes and JSON.
3. **Database tests**:
   - `test_database_refuses_overlapping_bookings` skips the API and inserts rows directly. It proves the constraint itself works.
   - `test_race_between_check_and_insert_returns_409` uses `monkeypatch` to make Layer 1 say "free". This copies the race from Step 11. The test checks that Layer 2 catches it and the API returns 409, not 500.

**Laravel.** `TestClient` ≈ `$this->postJson(...)`. The `db` fixture ≈ the `RefreshDatabase` trait. `dependency_overrides` ≈ `$this->app->instance(...)` / mocking.

**Try it.**

```bash
uv run pytest -v
```

You should see `27 passed` (from the repo root, `pnpm test` runs the same). Try breaking something: in `app/scheduling.py` change `start < busy_end` to `start <= busy_end`. Run the tests and see which ones fail and why. Then change it back.

---

## Step 14 – A bug I found while testing

After the tests passed, I ran the real server, made a booking, and restarted Postgres (`docker compose restart db`) to check the data was still there.

The data was there. But the **first** request after the restart returned **500 Internal Server Error**. The server log said:

```
psycopg.errors.AdminShutdown: terminating connection due to administrator command
```

**Why.** The engine keeps a pool of open connections. Postgres closed them when it restarted. The pool did not know, gave a dead connection to the next request, and that request failed.

**Fix.** One option in `app/database.py`:

```python
pool_pre_ping=True,
```

Now SQLAlchemy runs a tiny check before it uses a connection from the pool. If the connection is dead, it opens a new one. After the fix, the first request after a restart returns 200.

**Lesson.** Passing tests did not show this. The tests never restart the database. Always try the real app too.

---

# Part 2 – The monorepo and the web app

## Step 15 – One repo, two apps

**What.** A **monorepo** is one git repo that holds several apps. Here: the API (`apps/api`) and the web app (`apps/web`).

Why one repo:

- A change that touches both apps is **one commit and one pull request**.
- The web app's types come straight from the API's code (Step 16).
- One command starts everything.

**Where.** `pnpm-workspace.yaml`, `package.json` (root), `apps/api/package.json`

**How it works.**

```yaml
# pnpm-workspace.yaml
packages:
  - apps/*
```

This tells pnpm that every folder in `apps/` is a package of this workspace. There is **one** `pnpm-lock.yaml`, at the root. pnpm keeps each package once in a store (`node_modules/.pnpm` at the root), and each app's own `node_modules` only links to it.

`apps/api/package.json` holds **only commands**. The Python packages are still managed by uv (`pyproject.toml`). The file just lets pnpm run the API's commands:

```json
"scripts": {
  "dev": "uv run fastapi dev app/main.py --port 8000",
  "test": "uv run pytest",
  "migrate": "uv run alembic upgrade head",
  "openapi": "uv run python -m scripts.export_openapi"
}
```

The root `package.json` has the commands for the whole repo:

| Command (from the root) | What it does |
| --- | --- |
| `pnpm db:up` | Start Postgres (`docker compose up -d --wait`) |
| `pnpm db:down` | Stop Postgres, keep the data |
| `pnpm migrate` | Run the API's migrations |
| `pnpm dev` | Start the API **and** the web app together |
| `pnpm test` | Run the API's tests |
| `pnpm types` | Make the web app's TypeScript types from the API (Step 16) |
| `pnpm build` / `pnpm lint` | Build / lint the web app |

Two pnpm flags do the work:

| Flag | Meaning |
| --- | --- |
| `--filter api` | Run the command in the package named `api` only |
| `-r --parallel` | Run it in **every** package that has it, at the same time |

So `pnpm dev` runs `dev` in both apps at once. Each output line starts with `apps/api dev:` or `apps/web dev:`, so you can tell them apart.

**Why no Turborepo or Nx?** Those tools help when there are many packages and slow builds. Two apps don't need them.

| App | Port |
| --- | --- |
| API | 8000 |
| Web | 3100 |
| Postgres | 5433 |

**Try it.**

```bash
cd ~/Projects/fastapi-salon-api
pnpm install        # installs the web app's packages
pnpm db:up
pnpm migrate
pnpm dev            # API on :8000, web on :3100. Ctrl+C stops both.
```

Open **http://localhost:3100**.

---

## Step 16 – One contract: OpenAPI → TypeScript types

**What.** FastAPI already describes every endpoint and schema in an **OpenAPI** file. That file is what `/docs` is built from. The web app turns that file into TypeScript types. So the web code can't drift away from the API: if they stop matching, the type check fails.

**Where.** `apps/api/scripts/export_openapi.py`, `apps/api/openapi.json`, `apps/web/src/api/schema.d.ts`

**How it works.**

```
apps/api/app/schemas.py  ──(export_openapi.py)──►  apps/api/openapi.json  ──(openapi-typescript)──►  apps/web/src/api/schema.d.ts
```

1. `export_openapi.py` imports the app and calls `app.openapi()`. No server needed. It writes `openapi.json`.
2. `openapi-typescript` (a dev package in the web app) reads that file and writes `schema.d.ts`.
3. `pnpm types` runs both steps.

The web code takes its types from the generated file:

```ts
// apps/web/src/api/services.ts
export type Service = components["schemas"]["ServiceRead"];
```

What you get, straight from the Python schemas:

| Python (Step 7) | TypeScript (generated) |
| --- | --- |
| `price: Decimal` in `ServiceRead` | `price: string`, because the API sends money as text |
| `status: Literal["booked", "cancelled"]` | `status: "booked" \| "cancelled"` |
| `starts_at: datetime` | `starts_at: string` (an ISO date-time) |

**The rule:** when you change a schema in the API, run `pnpm types`, then `pnpm --filter web typecheck`. If the web code no longer fits, the type check tells you where, before anything runs.

Both `openapi.json` and `schema.d.ts` are committed. A reviewer then **sees** every API contract change in the pull request.

**`GET /salon`, a new endpoint.** The web app needs the salon's time zone, opening hours and closed days. Copying those settings into the web app would make two copies that can drift apart. So the API shares them (`app/routers/salon.py`, test in `tests/test_salon_api.py`).

**Try it.**

```bash
pnpm types
```

Then open `apps/web/src/api/schema.d.ts` and find `ServiceRead`.

---

## Step 17 – The web app calls the API from the server only

**What.** Every call to the API happens on the **Next.js server**. The browser only ever talks to Next.js.

```
Browser ──► Next.js server (:3100) ──► FastAPI (:8000) ──► Postgres (:5433)
```

**Where.** `apps/web/src/api/` — `apiFetch.ts`, `ApiError.ts`, `services.ts`, `bookings.ts`, `salon.ts`

**Why this way:**

- **No CORS setup.** CORS is a browser rule for one website calling **another** address. The browser never calls port 8000, so the API needs no CORS settings.
- **The API address stays on the server.** `API_URL` has no `NEXT_PUBLIC_` prefix, so Next.js never sends it to the browser.

**How it works.**

```ts
// apiFetch.ts (shortened)
const API_URL = process.env.API_URL ?? "http://localhost:8000";

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "content-type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    throw new ApiError(response.status, await readDetail(response));
  }
  return (await response.json()) as T;
}
```

- Any error status becomes an `ApiError` with the status and FastAPI's `detail` text.
- `readDetail` handles both shapes: `{"detail": "text"}` from `HTTPException`, and `{"detail": [...]}` from a 422.
- `getService` and `getBooking` return `null` on 404. The page then calls `notFound()`.
- One file per resource (`services.ts`, `bookings.ts`, `salon.ts`), each with its types from Step 16.

---

## Step 18 – Pages: a fast frame, then the data streams in

**What.** The app runs with **Cache Components** on (`cacheComponents: true` in `next.config.ts`; create-next-app 16.5 adds it). Its main rule: **anything that needs request data (URL values, API data) must sit inside `<Suspense>`.**

**Where.** `apps/web/src/app/page.tsx`, `services/[id]/page.tsx`, `bookings/page.tsx`, `bookings/[id]/page.tsx`

**How it works.**

```tsx
// services/[id]/page.tsx (shortened)
export default function ServicePage({ params, searchParams }: PageProps<"/services/[id]">) {
  return (
    <main>
      <Link href="/">← All services</Link>
      <Suspense fallback={<p>Loading free times…</p>}>
        <ServiceBooking params={params} searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function ServiceBooking({ params, searchParams }: PageProps<"/services/[id]">) {
  const [{ id }, query] = await Promise.all([params, searchParams]);
  const [service, salon] = await Promise.all([getService(id), getSalon()]);
  if (!service) notFound();
  // ... fetch free times for ?day= and render the form
}
```

| Part | What it does |
| --- | --- |
| `ServicePage` is **not** `async` | It has no data, so Next.js can send it at once: the header, the link and "Loading free times…". |
| `<Suspense fallback={...}>` | Shows the fallback first, then swaps in `ServiceBooking` when its data is ready, in the **same** response. |
| `params`, `searchParams` | These are **Promises** in Next.js 15+. `await` them inside the Suspense part. |
| `PageProps<"/services/[id]">` | A type Next.js makes from your folders, so `id` is known to exist. |
| `Promise.all([...])` | Runs two API calls at the same time instead of one after the other. |

`pnpm build` lists every page as **◐ Partial Prerender**: a static frame, plus data streamed per request.

**Choosing a day changes only the URL.** The day picker is a GET form:

```tsx
<Form action={`/services/${service.id}`}>
  <input type="date" name="day" defaultValue={day} />
  <button type="submit">Show free times</button>
</Form>
```

Sending it goes to `/services/1?day=2027-01-04`, and the page reads `?day=`. There is no `useState` and no `"use client"` anywhere in the app: every page is a Server Component. `Form` comes from `next/form`. It is an HTML form that navigates without a full page reload.

**Two things I found while testing:**

1. **"Not found" pages return status 200, not 404.** `notFound()` runs inside `<Suspense>`, after the response has already started with status 200. A status can't change once it is sent. Next.js still shows the 404 page and adds `<meta name="robots" content="noindex">`, so search engines skip it. The Next.js docs describe this (`not-found.md`). It is fine here. Where a real 404 status matters, check before the response starts.
2. **Hidden copies of old pages.** Next.js keeps recently visited pages in the page as **hidden** copies (React `<Activity>`), so going Back is instant. A test that looks for "the Day input" can then find more than one; tests must look only at what is visible.

---

## Step 19 – Forms that change data: Server Actions

**What.** A **Server Action** is a function that runs on the server when a form is sent. The form posts to Next.js, and Next.js calls the function with the form's data.

**Where.** `src/app/createServiceAction.ts`, `src/app/services/[id]/bookAction.ts`, `src/app/bookings/[id]/cancelAction.ts`

**How it works.**

```ts
// bookAction.ts (shortened)
"use server";

export async function bookAction(formData: FormData) {
  const serviceId = Number(formData.get("service_id"));
  const day = String(formData.get("day") ?? "");

  let booking: Booking;
  try {
    booking = await createBooking({ service_id: serviceId, starts_at: String(formData.get("starts_at")), ... });
  } catch (error) {
    if (error instanceof ApiError && (error.status === 409 || error.status === 422)) {
      const code = error.status === 409 ? "taken" : "invalid";
      redirect(`/services/${serviceId}?day=${encodeURIComponent(day)}&error=${code}`);
    }
    throw error;
  }
  redirect(`/bookings/${booking.id}?new=1`);
}
```

```tsx
// in the page
<form action={bookAction}> ... <button type="submit">Book</button> </form>
```

| Part | What it does |
| --- | --- |
| `"use server"` | Every function in this file runs on the server only. |
| `<form action={bookAction}>` | When the form is sent, Next.js calls `bookAction` with a `FormData`. |
| `formData.get("starts_at")` | The value of the form field with that `name`. |
| `redirect(...)` | Sends the browser to another page. It works by **throwing** a special signal, so the success `redirect` sits **after** the `try`/`catch`: inside `try`, the `catch` would catch it. |
| `?error=taken` | A short code, not the API's text. The page picks the message. No one can put their own text on the page with a link. |

**The flow:**

```
Book pressed → bookAction → POST /bookings on the API
   201 → redirect to /bookings/7?new=1          ("Your booking is saved.")
   409 → redirect to /services/1?day=…&error=taken   ("Sorry, that time is not free any more.")
```

- **The exact time text goes back.** Each time button's value is the exact `starts_at` text from free-times (`2027-01-04T10:00:00+05:30`), so the API gets back the same moment it offered.
- **Fresh data after a change.** The pages don't cache API data (no `"use cache"`). Every page load asks the API again, so after a redirect you always see the latest state.

**Time zone helpers** (`src/lib/`). Each one is a single function in its own file:

| Helper | What it does |
| --- | --- |
| `dayIn(tz, at?)` | The day of `at` (default: now) in the salon's time zone. `toISOString()` would give the UTC day, which is wrong in Colombo between 00:00 and 05:30. |
| `formatTime(iso, tz)` | `"…T10:00:00+05:30"` → `"10:00"`, in the salon's zone, not the server's or the browser's. |
| `formatDay(day)` | `"2027-01-04"` → `"Monday, 4 January 2027"` |
| `weekdayIndex(day)`, `weekdayName(i)` | Monday = 0 … Sunday = 6, the same numbers the API uses. |
| `isDay(value)` | Checks `?day=` looks like `YYYY-MM-DD` before it reaches the API. |

**What was tested:**

- **The browser test: 19 checks, all passed.** It was a one-off script run from outside the repo, so it is not in the project (idea 6 below adds tests like it). It added two services (and a duplicate: error shown), picked a day (33 times, 09:00–17:00), booked 10:00 (the slot is gone after), raced two tabs for 11:00 (the second got "not free any more"), checked Sunday (closed) and a past day, used the bookings list, cancelled (10:00 free again without a reload), opened two not-found pages, and found no browser console errors. The browser ran in **New York** time and still showed Colombo times.
- **A server in another time zone:** with the Next.js server's clock set to **Los Angeles** (still 25 December there), "today" was still Saturday 26 December (Colombo), and the bookings showed 10:00–11:00.

**Laravel.** A Server Action is like a `POST` route plus controller method that ends in `redirect()->route(...)`. Here it is just a function the form points to.

**Try it.** With `pnpm dev` running, open http://localhost:3100 and:

1. Add a service (and try the same name twice).
2. Open it, pick a future weekday, book a time.
3. Open the same service in a second tab and book the **same** time there.
4. Go to **Bookings**, open a booking, cancel it, then **Book another time**.

---

## Ideas to build next (exercises)

Each one practises something new:

1. **`PATCH /services/{id}`** to change a price. Practise: a schema where every field is optional, `model_dump(exclude_unset=True)`. Then run `pnpm types` and add an edit form.
2. **More than one stylist.** Add a `staff` table and `staff_id` on bookings. The constraint becomes "no overlap **for the same staff member**": `EXCLUDE USING gist (staff_id WITH =, tstzrange(...) WITH &&)`. This needs the `btree_gist` extension, which you add in a migration (`CREATE EXTENSION IF NOT EXISTS btree_gist`). Free times then come per stylist.
3. **Opening hours in a table** instead of settings, so each weekday can be different.
4. **A "Booking…" state on the button** while the form is sent: a small client component with `useFormStatus`.
5. **Run both apps in Docker.** Write a `Dockerfile` for each app, add them to `docker-compose.yml`, and use the service names (`db`, `api`) instead of `localhost`.
6. **Browser tests in the repo** with Playwright, so `pnpm test` also checks the web app.
7. **Async.** Change to `async def` endpoints with `create_async_engine` and `AsyncSession`. Compare the code.
8. **Sign-in** for the salon owner, so only they can add services or see phone numbers (OAuth2 with JWT, in the FastAPI docs under *Security*).
