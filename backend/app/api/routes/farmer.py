from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.models.user import User
from app.schemas.farmer import FarmerCreate, FarmerResponse, FarmerUpdate
from app.services.farmer_service import FarmerService

router = APIRouter(prefix="/farmers", tags=["farmers"])


def _owned_or_404(db: Session, farmer_id: int, user: User):
    farmer = FarmerService.get_owned_farmer(db, farmer_id, user.id)
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")
    return farmer


@router.post("", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
def create_farmer(
    request: Request,
    payload: FarmerCreate,
    db: Session = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> FarmerResponse:
    return FarmerResponse.model_validate(FarmerService.create_farmer(db, payload, user.id))


@router.get("", response_model=list[FarmerResponse])
@limiter.limit("60/minute")
def list_farmers(
    request: Request, db: Session = Depends(get_db_session), user: User = Depends(get_current_user)
) -> list[FarmerResponse]:
    return [FarmerResponse.model_validate(f) for f in FarmerService.list_farmers(db, user.id)]


@router.get("/{farmer_id}", response_model=FarmerResponse)
@limiter.limit("60/minute")
def get_farmer(
    request: Request,
    farmer_id: int,
    db: Session = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> FarmerResponse:
    return FarmerResponse.model_validate(_owned_or_404(db, farmer_id, user))


@router.put("/{farmer_id}", response_model=FarmerResponse)
@limiter.limit("30/minute")
def update_farmer(
    request: Request,
    farmer_id: int,
    payload: FarmerUpdate,
    db: Session = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> FarmerResponse:
    farmer = _owned_or_404(db, farmer_id, user)
    return FarmerResponse.model_validate(FarmerService.update_farmer(db, farmer, payload))


@router.delete("/{farmer_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("30/minute")
def delete_farmer(
    request: Request,
    farmer_id: int,
    db: Session = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> None:
    FarmerService.delete_farmer(db, _owned_or_404(db, farmer_id, user))
