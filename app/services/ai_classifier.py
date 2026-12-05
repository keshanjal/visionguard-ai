import io
from PIL import Image
from transformers import pipeline

class SemanticClassifier:
    def __init__(self):
        # Zero-shot image classification using CLIP (runs smoothly on CPU)
        self.classifier = pipeline(
            "zero-shot-image-classification",
            model="openai/clip-vit-base-patch32",
            device=-1  # Force CPU
        )
        self.candidate_labels = [
            "clean mobile or web user interface",
            "broken layout with overlapping text or elements",
            "blank screen or missing image error",
            "dark mode theme variation"
        ]

    def classify_screenshot(self, image_bytes: bytes) -> tuple[str, float]:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        results = self.classifier(image, candidate_labels=self.candidate_labels)
        top_prediction = results[0]
        return top_prediction["label"], round(float(top_prediction["score"]), 4)