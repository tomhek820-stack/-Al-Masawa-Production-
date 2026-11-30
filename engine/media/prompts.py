"""Prompt templates for original, text-free technology scene artwork."""
from __future__ import annotations

_STYLE = (
    "Photorealistic cinematic editorial photograph for a premium technology documentary, "
    "deep midnight navy environment, subtle electric-blue and cyan practical lighting, "
    "realistic materials, dramatic but natural lighting, crisp subject, shallow depth of field. "
    "No readable text, no letters, no numbers, no logos, no watermark, no UI labels. "
    "Square composition, keep the main subject centered with generous clean negative space."
)

_SCENES = {
    "app_ui": "A modern smartphone on a dark desk, elegant glowing abstract application interface made only of shapes and icons.",
    "terminal": "A realistic dark workstation with a widescreen monitor showing abstract unreadable terminal code, hands typing on a keyboard.",
    "device": "A macro cinematic photograph of a modern microprocessor and circuit board, fine electronic components in focus.",
    "data": "A physical transparent analytics display with abstract glowing bar charts and data curves, no readable labels.",
    "network": "A cinematic data center with illuminated server racks connected by subtle fiber-optic light paths.",
    "security": "A secure digital vault represented by a realistic biometric access device and illuminated shield-shaped glass architecture.",
    "bias": "A technology researcher examining a wall of abstract data patterns in a modern laboratory, thoughtful investigative mood.",
    "comparison": "A split composition showing two different outcomes of a controlled technology experiment, balanced cinematic lighting.",
    "workflow": "A close-up of an engineer's hands assembling a precise electronic system in a clean modern lab.",
    "ai_model": "A photorealistic neural-computing processor surrounded by subtle interconnected light filaments, advanced machine-learning atmosphere.",
    "error": "A computer diagnostics workstation showing a hardware warning light while an engineer investigates the issue, no readable text.",
    "concept": "A cinematic abstract visualization of connected computing hardware and flowing light, realistic physical scene.",
}


def scene_image_prompt(topic: str, category: str, narration_line: str = "") -> str:
    subject = _SCENES.get(category, _SCENES["concept"])
    context = (topic or "technology and artificial intelligence").strip()
    narrative = (narration_line or "").strip()
    detail = f"Specific narration context: {narrative}. " if narrative else ""
    return f"{_STYLE} Scene concept: {subject} {detail}Overall story context: {context}."
