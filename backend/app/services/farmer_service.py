"""Farmer profile business logic. Every query is scoped to the owning user."""

from sqlalchemy.orm import Session

from app.models.farmer import Farmer
from app.schemas.farmer import FarmerCreate, FarmerUpdate


class FarmerService:
    @staticmethod
    def create_farmer(db: Session, payload: FarmerCreate, owner_id: int) -> Farmer:
        farmer = Farmer(**payload.model_dump(), owner_id=owner_id)
        db.add(farmer)
        db.commit()
        db.refresh(farmer)
        return farmer

    @staticmethod
    def list_farmers(db: Session, owner_id: int) -> list[Farmer]:
        return db.query(Farmer).filter(Farmer.owner_id == owner_id).order_by(Farmer.id.desc()).all()

    @staticmethod
    def get_owned_farmer(db: Session, farmer_id: int, owner_id: int) -> Farmer | None:
        """Returns the farmer only if it belongs to `owner_id` (others look like 404, not 403)."""
        return db.query(Farmer).filter(Farmer.id == farmer_id, Farmer.owner_id == owner_id).first()

    @staticmethod
    def update_farmer(db: Session, farmer: Farmer, payload: FarmerUpdate) -> Farmer:
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(farmer, field, value)
        db.add(farmer)
        db.commit()
        db.refresh(farmer)
        return farmer

    @staticmethod
    def delete_farmer(db: Session, farmer: Farmer) -> None:
        db.delete(farmer)
        db.commit()
