from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class EndpointCandidate(BaseModel):
    module: str
    method: str
    path: str
    business_object: str
    description: str
    likely_filters: List[str] = Field(default_factory=list)
    child_resources: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    source_ref: Optional[str] = None


class CatalogSearchResult(BaseModel):
    query: str
    candidates: List[EndpointCandidate] = Field(default_factory=list)
