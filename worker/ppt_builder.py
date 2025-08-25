"""LLM-backed slide content generation and PPT builder.

Features:
- Properly handles title, bullets, two_column, content_image slides.
- Maps title slide content correctly to title/subtitle.
- Applies theme colors and font to all slides.
- Optional title slide background for a professional look.
"""

from __future__ import annotations
import os, uuid, logging
from typing import List, Dict, Any
from pydantic import BaseModel
from pptx import Presentation
from pptx.util import Pt, Inches
from pptx.dml.color import RGBColor

# -----------------------------
# Logging setup
# -----------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
# PPT builder utils
# -----------------------------
ASPECT = (Inches(13.33), Inches(7.5))  # 16:9

def _rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip('#')
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

def build_presentation(slides: List[Dict[str, Any]], theme: Dict[str, Any], out_dir: str) -> str:
    prs = Presentation()
    prs.slide_width, prs.slide_height = ASPECT

    primary = _rgb(theme.get("primary_color", "#2563EB"))
    text_col = _rgb(theme.get("text_color", "#111827"))
    font_family = theme.get("font_family", "Calibri")

    def style_textframe(tf, size=20, bold=False):
        for p in tf.paragraphs:
            p.font.size = Pt(size)
            p.font.name = font_family
            p.font.bold = bold
            p.font.color.rgb = text_col

    def add_blank_slide():
        slide_layout = prs.slide_layouts[6]  # Blank
        slide = prs.slides.add_slide(slide_layout)
        # Optional: fill background with primary color
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = primary
        return slide

    for idx, s in enumerate(slides):
        layout = s.get("layout")
        slide = add_blank_slide()

        # ---------- Title Slide ----------
        if layout == "title":
            # Optional professional title slide design
            tbox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(11), Inches(2.5))
            tf = tbox.text_frame
            tf.text = s.get("title") or "Untitled"
            style_textframe(tf, 48, bold=True)

            sub = s.get("subtitle")
            if sub:
                subbox = slide.shapes.add_textbox(Inches(1), Inches(4.5), Inches(11), Inches(1.5))
                stf = subbox.text_frame
                stf.text = sub
                style_textframe(stf, 28)

        # ---------- Bullets Slide ----------
        elif layout == "bullets":
            hd = slide.shapes.add_textbox(Inches(1), Inches(0.8), Inches(11), Inches(1.0)).text_frame
            hd.text = s.get("title") or ""
            style_textframe(hd, 36, bold=True)

            body = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(11), Inches(4.5)).text_frame
            pts = (s.get("content") or [])[:6]
            for i, txt in enumerate(pts):
                if i == 0:
                    body.text = f"• {txt}"
                else:
                    body.add_paragraph().text = f"• {txt}"
            style_textframe(body, 24)

        # ---------- Two Column Slide ----------
        elif layout == "two_column":
            hd = slide.shapes.add_textbox(Inches(1), Inches(0.8), Inches(11), Inches(1.0)).text_frame
            hd.text = s.get("title") or ""
            style_textframe(hd, 36, bold=True)

            left, right = s.get("columns") or [[""],[""]]
            ltf = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(5.5), Inches(4.5)).text_frame
            rtf = slide.shapes.add_textbox(Inches(7), Inches(2), Inches(5.5), Inches(4.5)).text_frame
            for i, txt in enumerate(left[:6]):
                if i == 0: ltf.text = f"• {txt}"
                else: ltf.add_paragraph().text = f"• {txt}"
            for i, txt in enumerate(right[:6]):
                if i == 0: rtf.text = f"• {txt}"
                else: rtf.add_paragraph().text = f"• {txt}"
            style_textframe(ltf, 22); style_textframe(rtf, 22)

        # ---------- Content + Image Slide ----------
        elif layout == "content_image":
            hd = slide.shapes.add_textbox(Inches(1), Inches(0.8), Inches(11), Inches(1.0)).text_frame
            hd.text = s.get("title") or ""
            style_textframe(hd, 36, bold=True)

            # Content
            ctf = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(7.5), Inches(4.5)).text_frame
            ctf.text = "\n".join(s.get("content") or [])
            style_textframe(ctf, 22)

            # Image placeholder
            ph = slide.shapes.add_textbox(Inches(9), Inches(2), Inches(3.5), Inches(3)).text_frame
            ph.text = s.get("image_placeholder") or "[Image Placeholder]"
            style_textframe(ph, 14)

        # ---------- Citations ----------
        cites = s.get("citations") or []
        if cites:
            ft = slide.shapes.add_textbox(Inches(1), Inches(6.8), Inches(11), Inches(0.5)).text_frame
            ft.text = "References: " + "; ".join(cites)
            style_textframe(ft, 12)

    os.makedirs(out_dir, exist_ok=True)
    fpath = os.path.join(out_dir, f"{uuid.uuid4().hex}.pptx")
    prs.save(fpath)
    return fpath


