from fastapi import FastAPI

from app.routers.bookings import router as bookings_router
from app.routers.salon import router as salon_router
from app.routers.services import router as services_router

app = FastAPI(title="Salon API", summary="Services, free times and bookings for one salon.")

app.include_router(salon_router)
app.include_router(services_router)
app.include_router(bookings_router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
