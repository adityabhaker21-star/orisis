from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.dependencies import get_db
from app.schemas.intelligence import TelemetryInput
from app.schemas.telemetry import TelemetryRecordOut
from app.db.models import TelemetryRecord

router = APIRouter()

@router.post("/ingest", response_model=TelemetryRecordOut)
def ingest_telemetry(data: TelemetryInput, db: Session = Depends(get_db)):
    """
    Receives live telemetry data and stores it in the PostgreSQL database.
    """
    db_record = TelemetryRecord(
        venue_id=data.venue_id,
        wind_speed_mph=data.wind_speed_mph,
        temperature_c=data.temperature_c,
        humidity_percent=data.humidity_percent,
        wbgt_index=data.wbgt_index
    )
    
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    
    return db_record