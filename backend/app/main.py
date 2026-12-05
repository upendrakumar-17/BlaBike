from fastapi import FastAPI
from sqlalchemy import text

from app.database.connection import engine

app = FastAPI(
    title="Bike Sharing API"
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