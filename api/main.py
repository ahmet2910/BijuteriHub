from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import get_db

app = FastAPI(title="BijuteriHub API", version="1.0.0")

@app.get("/")
def root():
    return {"mesaj": "BijuteriHub API aktif!"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"durum": "OK", "veritabani": "PostgreSQL baglantisi basarili"}