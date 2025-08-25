"""LLM-backed slide content generation with custom content support.

- If custom content is given, generate slides using it only.
- Otherwise, generate slides via LLM (OpenAI GPT).
- Handles title, bullets, two_column, content_image slides.
- Applies theme colors and font to all slides.
"""

from __future__ import annotations
import os
import json
import logging
from typing import Any, Dict, List
from pydantic import BaseModel
from openai import OpenAI

# -----------------------------
# Logging setup
# -----------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -----------------------------
# Config
# -----------------------------
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    raise ValueError("OPENAI_API_KEY must be set for LLM slide generation.")

client: OpenAI = OpenAI(api_key=API_KEY)


# -----------------------------
# Slide schema
# -----------------------------
class SlideSpec(BaseModel):
    layout: str
    title: str | None = None
    subtitle: str | None = None
    content: List[str] | None = None
    columns: List[List[str]] | None = None
    image_placeholder: str | None = None
    citations: List[str] | None = None
    theme: Dict[str, Any] | None = None
    title_color: str | None = None
    background_color: str | None = None
    font_family: str | None = None


# -----------------------------
# Slide normalization helper
# -----------------------------

def normalize_slides(slides_source: List[Dict[str, Any]], theme: Dict[str, Any]) -> List[Dict[str, Any]]:
    structured_slides = []
    for s in slides_source:
        layout = s.get("layout")

        # Map title slide content → title/subtitle
        if layout == "title" and s.get("content") and isinstance(s["content"], list):
            s["title"] = s["content"][0] if len(s["content"]) > 0 else None
            s["subtitle"] = s["content"][1] if len(s["content"]) > 1 else None
            s["content"] = None

        # Normalize two_column
        if layout == "two_column" and s.get("content"):
            left_col, right_col = [], []
            for i, row in enumerate(s["content"]):
                if isinstance(row, list):
                    left_col.append(row[0] if len(row) > 0 else "")
                    right_col.append(row[1] if len(row) > 1 else "")
            s["columns"] = [left_col, right_col]
            s["content"] = None

        # Ensure content is list
        if "content" in s and isinstance(s["content"], str):
            s["content"] = [s["content"]]

        # Apply theme
        s["theme"] = theme
        s["title_color"] = theme.get("text_color")
        s["background_color"] = theme.get("primary_color")
        s["font_family"] = theme.get("font_family")

        structured_slides.append(SlideSpec(**s).model_dump())
    return structured_slides


# -----------------------------
# Slide generation function
# -----------------------------
def generate_slide_plan(
        topic: str,
        num_slides: int,
        include_images: bool = True,
        custom_content: List[Dict[str, Any]] | None = None,
        slide_mix: List[str] | None = None,
        theme: Dict[str, Any] | None = None
) -> List[Dict[str, Any]]:
    theme = theme or {}
    structured_slides: List[Dict[str, Any]] = []

    if custom_content:
        logger.info("Using custom content for slides.")
        slides_source = custom_content[:num_slides]
    else:
        logger.info("Generating slides via LLM...")
        system_prompt = """
You are a professional presentation designer. Generate a slide deck on the given topic.
Output STRICT JSON only, no explanations.

Layouts allowed: title, bullets, two_column, content_image.

Rules:
1. Title slide: include topic and subtitle.
2. Bullets slides: include 3-5 concrete points with examples.
3. Two-column slides: include realistic pros and cons.
4. Content_image slides: include meaningful content and descriptive image_placeholder.
5. Include brief citations.
6. Apply the theme provided.
7. Ensure all fields have proper JSON types: content = list, columns = list[list[str]], image_placeholder = string or null.
8. Limit slide titles to descriptive text, no numbering.
9. 'image_placeholder' must be a **separate JSON key** from 'content'. Do NOT put key-value pairs inside arrays.

"""

        user_prompt = {
            "topic": topic,
            "num_slides": num_slides,
            "include_images": include_images,
            "slide_mix": slide_mix or [],
            "theme": theme
        }

        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_prompt)},
            ],
            temperature=0.6,
            max_tokens=2000
        )

        content = resp.choices[0].message.content
        logger.info("Raw LLM content:\n%s", content)

        try:
            data = json.loads(content)
            slides_source = data.get("slides", [])
        except json.JSONDecodeError as e:
            logger.error("Failed to parse LLM output: %s", content)
            raise ValueError(f"LLM output is invalid JSON: {e}") from e

    # -----------------------------
    # Normalize and structure slides
    # -----------------------------
    for s in slides_source[:num_slides]:
        layout = s.get("layout")
        # Normalize content
        if "content" in s:
            if isinstance(s["content"], str):
                s["content"] = [s["content"]]
            elif not isinstance(s["content"], list):
                s["content"] = None
        else:
            s["content"] = None

        # Normalize two_column
        if layout == "two_column" and s.get("content"):
            left_column, right_column = [], []
            for i, row in enumerate(s["content"]):
                if i == 0 and isinstance(row, list):
                    # headers
                    left_column.append(row[0] if len(row) > 0 else "")
                    right_column.append(row[1] if len(row) > 1 else "")
                elif isinstance(row, list):
                    left_column.append(row[0] if len(row) > 0 else "")
                    right_column.append(row[1] if len(row) > 1 else "")
            s["columns"] = [left_column, right_column]
            s["content"] = None

        # Normalize image_placeholder
        if "image_placeholder" not in s or not isinstance(s["image_placeholder"], str):
            # Try to detect if it was mistakenly put in content
            if s.get("content") and isinstance(s["content"], list):
                for i, item in enumerate(s["content"]):
                    if isinstance(item, dict) and "image_placeholder" in item:
                        s["image_placeholder"] = item.pop("image_placeholder")
                        # remove empty dicts if any
                        if not item:
                            s["content"].pop(i)
                        break
            else:
                s["image_placeholder"] = None

        # Apply theme
        s["theme"] = theme
        s["title_color"] = theme.get("text_color")
        s["background_color"] = theme.get("primary_color")
        s["font_family"] = theme.get("font_family")

        slide_obj = SlideSpec(**s).model_dump()
        logger.info("Parsed slide: %s", slide_obj)
        structured_slides.append(slide_obj)
    structured_slides = normalize_slides(slides_source[:num_slides], theme)
    return structured_slides
