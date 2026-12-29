# Salon booking app (learning project)

A small booking app for one salon: **services**, **free times** and **bookings**.
Built to learn FastAPI. [WALKTHROUGH.md](WALKTHROUGH.md) explains every part, step by step.

One repo, two apps:

| Folder | App | Stack | Port |
| --- | --- | --- | --- |
| `apps/api` | The API | FastAPI, SQLAlchemy, Alembic, PostgreSQL | 8000 |
| `apps/web` | The web app | Next.js (App Router, Server Components, Server Actions) | 3100 |

Postgres runs in Docker on host port **5433**.

## Quick start

You need Docker, [uv](https://docs.astral.sh/uv/), Node.js 20.9 or newer, and pnpm 10.

```bash
pnpm install                       # the web app's packages
pnpm db:up                         # start container
(cd apps/api && uv sync)           # the API's Python packages, into apps/api/.venv
pnpm migrate                       # create the tables
pnpm dev                           # start the API and the web app together
```

- Web app: http://localhost:3100
- API docs (try every endpoint): http://localhost:8000/docs

`Ctrl+C` stops both apps.


## Run it with Docker

You only need Docker. No Python, Node.js or pnpm.

```bash
docker compose up -d --build     # first time, or after changing the code
docker compose up -d             # later starts
```

- Web app: http://localhost:3000
- API docs: http://localhost:8080/docs

On start, Docker Compose runs the services in this order:

1. **db**: Postgres starts and waits until it is healthy.
2. **migrate**: creates or updates the tables, then stops.
3. **api**: starts once the migrations have finished.
4. **web**: starts after the API.

Stop:

```bash
docker compose down       # stop everything, keep the data
docker compose down -v    # stop everything and delete the data
```

The Docker ports (3000, 8080) are different from `pnpm dev` (3100, 8000), so both can run at the same time.

## Commands

Run them from the repo root.

| Command | What it does |
| --- | --- |
| `pnpm dev` | Start both apps |
| `pnpm test` | Run the API tests (Postgres must be running) |
| `pnpm types` | Write `apps/api/openapi.json` from the API, then the web app's types from it |
| `pnpm --filter web typecheck` | Check the web app's TypeScript |
| `pnpm lint` | Lint the web app |
| `pnpm build` | Build the web app |
| `pnpm migrate` | Run the API's migrations |
| `pnpm db:up` / `pnpm db:down` | Start / stop container (the data is kept) |

`apps/api/openapi.json` and `apps/web/src/api/schema.d.ts` are made by `pnpm types`.
Both are committed, so a change to the API contract shows up in the diff.
After changing a schema in the API, run `pnpm types`, then the type check.

## API endpoints

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/health` | Is the API up? |
| GET | `/salon` | Time zone, opening hours, closed days, slot length |
| POST | `/services` | Add a service (name, duration, price) |
| GET | `/services` | List services |
| GET | `/services/{id}` | One service |
| GET | `/services/{id}/free-times?day=2027-01-04` | Start times when this service fits |
| POST | `/bookings` | Book a free time |
| GET | `/bookings?day=2027-01-04` | List bookings (the day is optional) |
| GET | `/bookings/{id}` | One booking |
| POST | `/bookings/{id}/cancel` | Cancel a booking |

## Web pages

| Page | What you can do |
| --- | --- |
| `/` | See opening hours and services, add a service |
| `/services/{id}?day=…` | Pick a day and a free time, book it |
| `/bookings/{id}` | See a booking, cancel it |
| `/bookings?day=…` | All bookings on one day |

## Settings

- API: `apps/api/.env` (copy from `apps/api/.env.example`). Salon time zone, opening hours, closed days, slot length, database address.
- Web: `apps/web/.env.local` (copy from `apps/web/.env.example`), only if the API is not on `http://localhost:8000`.

## Stop

```bash
# Ctrl+C stops the apps
pnpm db:down                  # stop containers, keep the data
docker compose down -v        # stop containers and delete the data
```
