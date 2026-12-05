from pydantic import BaseModel, Field
from typing import List, Optional

class BoundingBox(BaseModel):
    x: int = Field(..., ge=0, description="Top-left X coordinate in pixels")
    y: int = Field(..., ge=0, description="Top-left Y coordinate in pixels")
    width: int = Field(..., gt=0, description="Box width in pixels")
    height: int = Field(..., gt=0, description="Box height in pixels")

class ComparisonResponse(BaseModel):
    ssim_score: float = Field(..., description="Similarity score from 0.0 to 1.0")
    is_blank_screen: bool = Field(..., description="True if candidate image has near-zero pixel variance")
    regression_detected: bool
    defect_count: int
    ignored_regions_count: int = Field(0, description="Number of dynamic regions masked prior to SSIM")
    bounding_boxes: List[BoundingBox]
    ai_semantic_label: str
    ai_confidence: float
    diff_image_base64: str = Field(..., description="Base64 encoded PNG highlighting UI diffs and masked zones")

class BaselineInfo(BaseModel):
    id: int
    screen_name: str
    viewport: str
    branch: str
    approved_by: str
    default_ignore_regions: List[BoundingBox]

class NamedComparisonResponse(ComparisonResponse):
    screen_name: str
    viewport: str
    branch: str
    baseline_created: bool = Field(False, description="True if auto-baselined on first run")