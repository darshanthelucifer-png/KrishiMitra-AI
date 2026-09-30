"""
FarmerService encapsulates all farmer profile business logic.

Learning focus (Python concepts):
- Object-Oriented Design: class-based service separation.
- staticmethod usage: pure operations that don't need class instance state.
- Type hints with Optional and domain-specific return types.
"""

from sqlalchemy.orm import Session

from app.models.farmer import Farmer
from app.schemas.farmer import FarmerCreate, FarmerUpdate


class FarmerService:
    """Business logic for creating and managing farmer profiles."""

    @staticmethod
    def create_farmer(db: Session, payload: FarmerCreate) -> Farmer:
        farmer = Farmer(**payload.model_dump())
        db.add(farmer)
        db.commit()
        db.refresh(farmer)
        return farmer

    @staticmethod
    def list_farmers(db: Session) -> list[Farmer]:
        return db.query(Farmer).order_by(Farmer.id.desc()).all()

    @staticmethod
    def get_farmer_by_id(db: Session, farmer_id: int) -> Farmer | None:
        return db.query(Farmer).filter(Farmer.id == farmer_id).first()

    @staticmethod
    def update_farmer(db: Session, farmer: Farmer, payload: FarmerUpdate) -> Farmer:
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(farmer, field, value)

        db.add(farmer)
        db.commit()
        db.refresh(farmer)
        return farmer

    @staticmethod
    def delete_farmer(db: Session, farmer: Farmer) -> None:
        db.delete(farmer)
        db.commit()
