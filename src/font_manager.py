"""
Font manager with system detection and bundled fallback.
Tries system Calibri (Windows) first, then falls back to bundled Inter fonts.
"""

import os

# Paths to bundled Inter fonts (shipped in assets/fonts/)
_ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")


def get_fonts():
    """Return (regular, bold, italic, light) font file paths.

    Resolution order:
    1. Windows Calibri system fonts
    2. macOS Calibri (Office installation)
    3. Bundled Inter fonts (always available)
    """
    # Windows Calibri
    win_fonts = "C:/Windows/Fonts"
    calibri = (
        os.path.join(win_fonts, "calibri.ttf"),
        os.path.join(win_fonts, "calibrib.ttf"),
        os.path.join(win_fonts, "calibrii.ttf"),
        os.path.join(win_fonts, "calibril.ttf"),
    )
    if all(os.path.exists(p) for p in calibri):
        return calibri

    # macOS Calibri (Microsoft Office installation)
    mac_fonts = "/Library/Fonts"
    mac_calibri = (
        os.path.join(mac_fonts, "Calibri.ttf"),
        os.path.join(mac_fonts, "Calibri Bold.ttf"),
        os.path.join(mac_fonts, "Calibri Italic.ttf"),
        os.path.join(mac_fonts, "Calibri Light.ttf"),
    )
    if all(os.path.exists(p) for p in mac_calibri):
        return mac_calibri

    # Bundled Inter fonts (fallback — always works)
    inter = (
        os.path.join(_ASSETS_DIR, "Inter-Regular.ttf"),
        os.path.join(_ASSETS_DIR, "Inter-Bold.ttf"),
        os.path.join(_ASSETS_DIR, "Inter-Italic.ttf"),
        os.path.join(_ASSETS_DIR, "Inter-Light.ttf"),
    )
    if all(os.path.exists(p) for p in inter):
        return inter

    raise FileNotFoundError(
        "No fonts found. Ensure assets/fonts/ contains Inter-*.ttf files.\n"
        "Download from: https://github.com/rsms/inter/releases"
    )
