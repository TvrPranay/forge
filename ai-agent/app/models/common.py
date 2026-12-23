from typing import Literal

from pydantic import BaseModel, ConfigDict


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HealthResponse(Schema):
    status: Literal["ok"]


class ServiceStatus(Schema):
    service: str
    evaluation_available: bool
