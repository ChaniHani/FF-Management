from pydantic import BaseModel

from app.domain.models import Environment, Name, Status


class CreateFlagRequest(BaseModel):
    key: Name
    environments: dict[Environment, Status] = {}  # per environment: on/off + tenant IDs
