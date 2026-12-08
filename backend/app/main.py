from fastapi import FastAPI
from sqlalchemy import text

from app.database.connection import engine
from app.api.v1.endpoints.auth import router as auth_router


app = FastAPI(
    title="Bla Bike API",
    version="1.0.0"
)


# Register API routers
app.include_router(
    auth_router,
    prefix="/api/v1"
)


@app.get("/")
def home():
    return {"message": "Bla Bike API is running!"}


@app.get("/test-db")
def test_db():

    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))

        return {
            "database": "Connected",
            "result": result.scalar()
        }
