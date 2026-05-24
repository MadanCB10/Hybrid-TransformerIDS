from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class SinglePredictionRequest(BaseModel):
    # The payload can contain any dictionary of keys (network traffic features)
    features: Dict[str, Any] = Field(
        ..., 
        description="Dictionary of features for a single network flow mimicking UNSW-NB15 features."
    )

class BatchPredictionRequest(BaseModel):
    samples: List[Dict[str, Any]] = Field(
        ...,
        description="List of network flows for batch prediction."
    )
