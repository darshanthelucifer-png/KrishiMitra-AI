from pydantic import BaseModel, ConfigDict, Field


class FarmerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    language: str = Field(default="kn", max_length=20)
    latitude: float | None = None
    longitude: float | None = None
    owner_id: int | None = None


class FarmerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    language: str | None = Field(default=None, max_length=20)
    latitude: float | None = None
    longitude: float | None = None


class FarmerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int | None
    name: str
    phone: str
    language: str
    latitude: float | None
    longitude: float | None
