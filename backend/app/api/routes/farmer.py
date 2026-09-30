from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db_session
from app.core.rate_limit import limiter
from app.schemas.farmer import FarmerCreate, FarmerResponse, FarmerUpdate
from app.services.farmer_service import FarmerService

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.post("", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
def create_farmer(request: Request, payload: FarmerCreate, db: Session = Depends(get_db_session)) -> FarmerResponse:
    farmer = FarmerService.create_farmer(db, payload)
    return FarmerResponse.model_validate(farmer)


@router.get("", response_model=list[FarmerResponse])
@limiter.limit("60/minute")
def list_farmers(request: Request, db: Session = Depends(get_db_session)) -> list[FarmerResponse]:
    farmers = FarmerService.list_farmers(db)
    return [FarmerResponse.model_validate(item) for item in farmers]


@router.get("/{farmer_id}", response_model=FarmerResponse)
@limiter.limit("60/minute")
def get_farmer(request: Request, farmer_id: int, db: Session = Depends(get_db_session)) -> FarmerResponse:
    farmer = FarmerService.get_farmer_by_id(db, farmer_id)
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")
    return FarmerResponse.model_validate(farmer)


@router.put("/{farmer_id}", response_model=FarmerResponse)
@limiter.limit("30/minute")
def update_farmer(
    request: Request,
    farmer_id: int,
    payload: FarmerUpdate,
    db: Session = Depends(get_db_session),
) -> FarmerResponse:
    farmer = FarmerService.get_farmer_by_id(db, farmer_id)
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")

    updated_farmer = FarmerService.update_farmer(db, farmer, payload)
    return FarmerResponse.model_validate(updated_farmer)


@router.delete("/{farmer_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("30/minute")
def delete_farmer(request: Request, farmer_id: int, db: Session = Depends(get_db_session)) -> None:
    farmer = FarmerService.get_farmer_by_id(db, farmer_id)
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")

    FarmerService.delete_farmer(db, farmer)

