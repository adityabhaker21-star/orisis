from fastapi import APIRouter, HTTPException
from app.schemas.intelligence import TelemetryInput, DashboardResponse
from app.services.ml_service import ml_service
from app.services.llm_service import LLMIntelligenceService

router = APIRouter()

@router.post("/intelligence", response_model=DashboardResponse)
async def get_dashboard_intelligence(telemetry: TelemetryInput):
    try:
        # 1. Run ML Inference (Synchronous/CPU-bound)
        ml_analysis = ml_service.predict_risk(telemetry)
        
        # 2. Generate LLM Insights (Asynchronous/I-O bound)
        llm_insights = await LLMIntelligenceService.generate_insights(telemetry, ml_analysis)
        
        # 3. Assemble Payload
        return DashboardResponse(
            telemetry_echo=telemetry,
            ml_analysis=ml_analysis,
            llm_insights=llm_insights
        )
        
    except ValueError as ve:
        raise HTTPException(status_code=503, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Intelligence Pipeline Error")