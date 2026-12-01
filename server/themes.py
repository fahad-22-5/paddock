"""Dock themes. Each paired device has its own, chosen in the PC console.

The id is set as <html data-theme="..."> in the web app; "classic" means no attribute.
"""
from __future__ import annotations

DEFAULT = "classic"
THEMES = {
    "classic": {"name": "Classic", "description": "Dark glass with your accent colour."},
    "nightshift": {"name": "Night Shift", "description": "Warm black, signal red, bold type and hard shadows."},
    "nightshift-paper": {"name": "Night Shift Paper", "description": "Night Shift on light paper."},
    "phosphor": {"name": "Phosphor", "description": "Retro CRT terminal: green phosphor on black, scanlines, monospace."},
    "phosphor-amber": {"name": "Phosphor Amber", "description": "The CRT terminal in amber."},
    "windows11": {"name": "Windows 11", "description": "Fluent design, dark: Mica, Segoe UI and a taskbar-style page bar."},
    "windows11-light": {"name": "Windows 11 Light", "description": "Fluent design, light."},
}


def clean(theme: object) -> str:
    return theme if isinstance(theme, str) and theme in THEMES else DEFAULT


def listing() -> list[dict]:
    return [{"id": k, **v} for k, v in THEMES.items()]
