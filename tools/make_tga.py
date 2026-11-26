#!/usr/bin/env python3
"""
make_tga.py - rebuild the game textures (.tga) from the PNG masters in textures/.

The .tga files are 48-64 MB each, so the git repo stores only the PNG masters and
you run this once after cloning (and again after editing a PNG):

    python tools\\make_tga.py               # 4096 x 4096 (default, same as make_livery.py)
    python tools\\make_tga.py --size 2048   # smaller, faster to convert

Writes to mod_src/vehicle/truck/ashokleyland_vishwamitri/:
  gsrtc_livery.tga, gsrtc_livery_weathered.tga   RGBA: colour + specular mask in alpha
  gsrtc_livery_nmap.tga, gsrtc_livery_weathered_nmap.tga   normal maps
Needs only Pillow (pip install pillow) - no libraqm, unlike make_livery.py.
"""
import argparse
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "textures"
DST = HERE.parent / "mod_src/vehicle/truck/ashokleyland_vishwamitri"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=4096, choices=(1024, 2048, 4096))
    n = ap.parse_args().size
    DST.mkdir(parents=True, exist_ok=True)
    for name in ("gsrtc_livery", "gsrtc_livery_weathered"):
        rgba = Image.open(SRC / f"{name}.png").convert("RGBA")
        rgba.putalpha(Image.open(SRC / f"{name}_spec.png").convert("L"))
        rgba.resize((n, n), Image.LANCZOS).save(DST / f"{name}.tga")
        print("wrote", DST / f"{name}.tga")
    for name in ("gsrtc_livery_nmap", "gsrtc_livery_weathered_nmap"):
        Image.open(SRC / f"{name}.png").convert("RGB").resize((n, n), Image.LANCZOS).save(DST / f"{name}.tga")
        print("wrote", DST / f"{name}.tga")


if __name__ == "__main__":
    main()
