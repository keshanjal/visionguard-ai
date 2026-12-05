from pydantic import BaseModel, Field
from typing import List

class BoundingBox(BaseModel):
    x: int
    y: int
    width: int
    height: int

class ComparisonResponse(BaseModel):
    ssim_score: float = Field(..., description="Similarity score from 0.0 to 1.0")
    is_blank_screen: bool = Field(..., description="True if candidate image has near-zero pixel variance")
    regression_detected: bool
    defect_count: int
    bounding_boxes: List[BoundingBox]
    ai_semantic_label: str
    ai_confidence: float
    diff_image_base64: str = Field(..., description="Base64 encoded PNG highlighting UI diffs")