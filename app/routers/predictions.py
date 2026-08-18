from fastapi import APIRouter, HTTPException, status
from app.schemas.predictions import (
    CropRecommendationRequest, CropRecommendationResponse,
    PlantationDayRequest, PlantationDayResponse,
    HarvestDaysRequest, HarvestDaysResponse
)
from app.services.prediction_service import prediction_service

router = APIRouter(prefix="/api/predict", tags=["ml_predictions"])


@router.post("/crop", response_model=CropRecommendationResponse, status_code=status.HTTP_200_OK)
def predict_crop(req: CropRecommendationRequest):
    """MODEL 1: Predict recommended crop based on agricultural & climate conditions."""
    try:
        res = prediction_service.predict_crop(
            N=req.N, P=req.P, K=req.K,
            temperature=req.temperature, humidity=req.humidity,
            ph=req.ph, rainfall=req.rainfall,
            soil_type=req.soil_type, region=req.region
        )
        return CropRecommendationResponse(**res)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Prediction error: {str(e)}")


@router.post("/plantation-day", response_model=PlantationDayResponse, status_code=status.HTTP_200_OK)
def predict_plantation_day(req: PlantationDayRequest):
    """MODEL 2: Predict recommended plantation day of the year based on conditions and target crop."""
    try:
        res = prediction_service.predict_plantation_day(
            N=req.N, P=req.P, K=req.K,
            temperature=req.temperature, humidity=req.humidity,
            ph=req.ph, rainfall=req.rainfall,
            soil_type=req.soil_type, region=req.region,
            crop=req.crop
        )
        return PlantationDayResponse(**res)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Prediction error: {str(e)}")


@router.post("/harvest-days", response_model=HarvestDaysResponse, status_code=status.HTTP_200_OK)
def predict_harvest_days(req: HarvestDaysRequest):
    """MODEL 3: Predict estimated days until harvest based on conditions and crop."""
    try:
        res = prediction_service.predict_harvest_days(
            N=req.N, P=req.P, K=req.K,
            temperature=req.temperature, humidity=req.humidity,
            ph=req.ph, rainfall=req.rainfall,
            soil_type=req.soil_type, region=req.region,
            crop=req.crop
        )
        return HarvestDaysResponse(**res)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Prediction error: {str(e)}")
