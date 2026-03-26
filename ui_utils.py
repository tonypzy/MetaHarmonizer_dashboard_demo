from __future__ import annotations

import html
import json

import streamlit as st
import streamlit.components.v1 as components

from constants import REVIEW_STATE_COLORS, STATUS_BADGE_COLORS, STYLE_BLOCK


def inject_styles() -> None:
    st.markdown(STYLE_BLOCK, unsafe_allow_html=True)


def inject_keyboard_shortcuts(shortcuts: dict[str, str]) -> None:
    if not shortcuts:
        return
    script = """
    <script>
    const doc = window.parent.document;
    const parentWindow = window.parent.window;
    const shortcuts = """
    script += json.dumps(shortcuts)
    script += """
    ;
    if (!doc) {
        throw new Error("Keyboard shortcuts require the Streamlit document context.");
    }
    if (parentWindow.__mhShortcutListener) {
        doc.removeEventListener("keydown", parentWindow.__mhShortcutListener);
    }
    parentWindow.__mhShortcutListener = function(event) {
        const target = event.target || {};
        const tag = (target.tagName || "").toLowerCase();
        const typing = ["input", "textarea", "select"].includes(tag) || target.isContentEditable;
        if (typing) {
            return;
        }
        for (const [key, combo] of Object.entries(shortcuts)) {
            if (event.key.toLowerCase() === combo.toLowerCase()) {
                const button = doc.querySelector(`.st-key-${key} button`);
                if (button) {
                    event.preventDefault();
                    button.click();
                    button.focus();
                    return;
                }
            }
        }
    };
    doc.addEventListener("keydown", parentWindow.__mhShortcutListener);
    </script>
    """
    components.html(script, height=0, width=0)


def _badge_palette(label: str, palette: dict[str, dict[str, str]]) -> dict[str, str]:
    return palette.get(label, {"text": "#19323C", "bg": "#EDF3F5", "border": "#CBD6DA"})


def badge(label: str, kind: str = "review") -> str:
    palette = REVIEW_STATE_COLORS if kind == "review" else STATUS_BADGE_COLORS
    colors = _badge_palette(label, palette)
    safe_text = html.escape(str(label))
    return (
        f'<span class="mh-state-pill" style="color:{colors["text"]};'
        f'background:{colors["bg"]};border-color:{colors["border"]};">{safe_text}</span>'
    )


def render_keycap(text: str) -> str:
    return f'<span class="mh-key">{html.escape(str(text).upper())}</span>'


def metric_card(label: str, value: object, note: str) -> str:
    return (
        '<div class="mh-card">'
        f'<div class="mh-card-label">{html.escape(str(label))}</div>'
        f'<div class="mh-card-value">{html.escape(str(value))}</div>'
        f'<div class="mh-card-subtext">{html.escape(str(note))}</div>'
        "</div>"
    )


def confidence_markup(score: int) -> str:
    return (
        f'<div class="mh-row-value"><strong>{int(score)}%</strong>'
        f'<div style="height:8px;border-radius:999px;background:#dbe6ea;margin-top:0.25rem;">'
        f'<div style="width:{int(score)}%;height:8px;border-radius:999px;'
        'background:linear-gradient(90deg,#266a6f,#b05b22);"></div>'
        "</div></div>"
    )


def job_label(job: dict[str, object]) -> str:
    return f'{job["study_name"]} | {job["filename"]} | {job["status"].title()} | {job["progress"]}%'
