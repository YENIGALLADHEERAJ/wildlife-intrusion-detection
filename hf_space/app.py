"""Hugging Face app behind the website's upload box.

Deployed with a copy of the wildlife package. It returns boxes and warnings as
JSON; the website draws them over the visitor's own copy of the file.
"""

from pathlib import Path

import spaces  # must be imported before torch

import gradio as gr
import torch

from wildlife.config import Settings
from wildlife.model import WildlifeModel
from wildlife.web import VIDEO_TYPES, analyze_file

settings = Settings()
model = WildlifeModel(settings)


def seconds_needed(path: str) -> int:
    """Ask for little GPU time on photos, so visitors can upload more often."""
    return 60 if Path(path).suffix.lower() in VIDEO_TYPES else 20


@spaces.GPU(duration=seconds_needed)
def run(path: str) -> dict:
    try:
        # On the shared GPU the model's weights track gradients again after loading.
        with torch.no_grad():
            return analyze_file(path, model, settings)
    except ValueError as error:
        return {"error": str(error)}


def analyze(path: str | None) -> dict:
    if not path:
        return {"error": "Choose a photo or video first."}
    return run(path)


demo = gr.Interface(
    analyze,
    gr.File(file_types=["image", "video"], type="filepath", label="Photo or short video"),
    gr.JSON(label="Result"),
    api_name="analyze",
    title="Wildfence: wildlife detection",
    description="Upload a photo, or a video up to 30 seconds. A course demo, not a safety system.",
    flagging_mode="never",
    # Remove uploaded files after half an hour.
    delete_cache=(1800, 1800),
)
demo.queue(max_size=12).launch(max_file_size="40mb")
