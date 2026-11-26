#!/usr/bin/env python3
"""
build_scs.py - check the mod folder and pack it into a .scs file.

  python build_scs.py --check                 # only validate
  python build_scs.py                         # validate + build dist/gsrtc_vishwamitri_bus.scs
  python build_scs.py --install "C:\\Users\\<you>\\Documents\\Euro Truck Simulator 2\\mod"

Checks: manifest/icon/description present, icon size 276x162, braces balanced,
no leftover @@DONOR placeholders, every model/texture path referenced in .sii/.mat/.tobj
exists in the mod (or is a vanilla path you know exists), dealer entry present.
"""
import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent / "mod_src"
OUT = HERE.parent / "dist" / "gsrtc_vishwamitri_bus.scs"
OWN_PREFIXES = ("/vehicle/truck/ashokleyland_vishwamitri/",)


def check(mod: Path):
    errors, warns = [], []
    for f in ("manifest.sii", "description.txt", "mod_icon.jpg"):
        if not (mod / f).exists():
            (errors if f == "manifest.sii" else warns).append(f"missing {f}")
    icon = mod / "mod_icon.jpg"
    if icon.exists():
        try:
            from PIL import Image
            if Image.open(icon).size != (276, 162):
                errors.append("mod_icon.jpg must be 276x162")
        except ImportError:
            pass

    for f in sorted(mod.rglob("*")):
        if f.suffix not in (".sii", ".sui", ".mat", ".tobj"):
            continue
        rel = f.relative_to(mod)
        try:
            t = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binary tobj
        stripped = re.sub(r'"[^"]*"', '""', t)
        stripped = re.sub(r"//.*|#.*", "", stripped)
        if stripped.count("{") != stripped.count("}"):
            errors.append(f"{rel}: unbalanced braces")
        if "@@DONOR_LINES" in t:
            warns.append(f"{rel}: donor placeholders not filled (run pull_vanilla.py)")
        for p in re.findall(r'"(/vehicle/[^"|#]+\.(?:pmd|pmc|pmg|mat|tobj|dds))"', t):
            if p.startswith(OWN_PREFIXES) and not (mod / p.lstrip("/")).exists():
                (errors if p.endswith((".pmd", ".pmg")) else warns).append(f"{rel}: missing {p}")

    # def paths pointing into our own brand folder must exist in the mod
    own_def = "/def/vehicle/truck/ashokleyland.vishwamitri/"
    for f in sorted(mod.rglob("*.sii")):
        try:
            t = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for p in set(re.findall(re.escape(own_def) + r"[\w./-]+\.sii", t)):
            if not (mod / p.lstrip("/")).exists():
                errors.append(f"{f.relative_to(mod)}: references missing {p}")

    truck = mod / "def/vehicle/truck/ashokleyland.vishwamitri"
    if not (truck / "data.sii").exists():
        errors.append("data.sii missing (run pull_vanilla.py)")
    dealer = mod / "def/vehicle/truck_dealer"
    if not (dealer.exists() and any(dealer.rglob("*.sii"))):
        warns.append("no dealer entry: the bus will not be buyable")
    return errors, warns


def build(mod: Path, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(mod.rglob("*")):
            if f.is_file() and not f.name.startswith(".") and f.suffix not in (".blend", ".blend1", ".pim", ".pit", ".pic", ".pip", ".pis", ".pia", ".psd", ".xcf", ".tga"):
                z.write(f, f.relative_to(mod).as_posix())
                n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", default=str(MOD))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--install", help="ETS2 mod folder to copy the .scs into")
    a = ap.parse_args()
    mod = Path(a.mod)
    errors, warns = check(mod)
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    if errors:
        sys.exit("Fix errors before building.")
    print("Checks passed." if not warns else "Checks passed with warnings.")
    if a.check:
        return
    n = build(mod, OUT)
    print(f"Built {OUT} ({n} files, {OUT.stat().st_size/1e6:.1f} MB)")
    if a.install:
        dst = Path(a.install) / OUT.name
        shutil.copy2(OUT, dst)
        print("Installed ->", dst)


if __name__ == "__main__":
    main()
