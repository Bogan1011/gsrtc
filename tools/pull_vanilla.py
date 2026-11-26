#!/usr/bin/env python3
"""
pull_vanilla.py - borrow the version-sensitive parts of a stock ETS2 truck.

Why: ETS2 definition formats change between updates (e.g. accessory_truck_data
info[] order changed in 1.61). Instead of hard-coding them, this script copies
them from a vanilla truck in YOUR game version and wires them to the bus:

  * data.sii           cameras, fallback rules, require[] (info/fallback rewritten)
  * interior/          donor interior model (temporary, until you build your own)
  * head_light/, sound/, paint_job/default, other non-model folders
  * sounds[] / icon / shadow lines injected into the bus chassis/cabin/engine/
    transmission files where they say  // @@DONOR_LINES:<folder>:<attr>@@
  * a dealer entry (wheels, tyres, etc.) in def/vehicle/truck_dealer/ashokleyland/

Usage:
  1. Extract def.scs (and base.scs if you want to import models) with the
     official "SCS Extractor" into e.g.  C:\\ets2_extracted
  2. python pull_vanilla.py --base C:\\ets2_extracted --list
  3. python pull_vanilla.py --base C:\\ets2_extracted --donor renault.t --mod ..\\mod_src

Pick a 4x2 donor. Run it again any time after a game update (use --force).
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

BRAND = "ashokleyland"
MODEL = "vishwamitri"
TOKEN = f"{BRAND}.{MODEL}"
BRAND_NAME = "Ashok Leyland"
MODEL_NAME = "Vishwamitri (GSRTC)"

# folders the bus defines itself
OWN = {
    "chassis": "chassis/bus_4x2.sii",
    "cabin": "cabin/bus_front.sii",
    "engine": "engine/h6_197.sii",
    "transmission": "transmission/al_6s_manual.sii",
}
SKIP_FOLDERS = set(OWN) | {"accessory"}

UNIT_RE = re.compile(r"^[ \t]*([A-Za-z_]\w*)[ \t]*:[ \t]*([\w.]+)\s*\{", re.M)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def write(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def token_re(donor: str):
    return re.compile(r"(?<![\w])" + re.escape(donor) + r"(?![\w])")


def rename(text: str, donor: str) -> str:
    """Rename donor token -> bus token, except on camera lines (cameras are
    global units defined elsewhere in the game and must keep their names)."""
    rx = token_re(donor)
    out = []
    for line in text.splitlines(keepends=True):
        out.append(line if "camera" in line else rx.sub(TOKEN, line))
    return "".join(out)


def split_units(text: str):
    """Return list of (type, name, body_text, start, end) for top-level units."""
    units = []
    for m in UNIT_RE.finditer(text):
        depth, i = 0, m.end() - 1
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        units.append((m.group(1), m.group(2), text[m.start():i + 1], m.start(), i + 1))
    return units


def attr_lines(text: str, attr: str):
    rx = re.compile(r"^\s*" + re.escape(attr) + r"\s*(\[\d*\])?\s*:", re.M)
    return [l.strip() for l in text.splitlines() if rx.match(l)]


# ---------------------------------------------------------------- steps

def copy_support_folders(donor_dir: Path, out_dir: Path, donor: str, force: bool):
    copied = []
    for sub in sorted(p for p in donor_dir.iterdir() if p.is_dir()):
        if sub.name in SKIP_FOLDERS:
            continue
        files = sorted(sub.rglob("*"))
        if sub.name == "paint_job":
            # keep only the stock/default paint jobs; others use donor-specific masks
            files = [f for f in files if f.is_file() and ("default" in f.name or f.suffix == ".sui")]
            if not any(f.suffix == ".sii" for f in files):
                files = [f for f in sorted(sub.glob("*.sii"))][:1]
        for f in files:
            if not f.is_file():
                continue
            dst = out_dir / f.relative_to(donor_dir)
            if dst.exists() and not force:
                continue
            if f.suffix in (".sii", ".sui", ".dat"):
                write(dst, rename(read(f), donor))
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
            copied.append(dst.relative_to(out_dir))
    # loose .sui includes in donor root (data.sii may include them)
    for f in donor_dir.glob("*.sui"):
        write(out_dir / f.name, rename(read(f), donor))
        copied.append(Path(f.name))
    return copied


def build_data_sii(donor_dir: Path, out_dir: Path, donor: str):
    text = read(donor_dir / "data.sii")
    text = re.sub(r"(accessory_truck_data\s*:\s*)vehicle\.[\w.]+",
                  r"\1vehicle." + TOKEN, text)

    # info[]: first = brand, second = model name. CHECK against the current wiki order (1.61+)!
    n = [0]

    def info_sub(m):
        n[0] += 1
        val = {1: BRAND_NAME, 2: MODEL_NAME}.get(n[0])
        return f'{m.group(1)}"{val}"' if val else m.group(0)
    text = re.sub(r'(^\s*info\s*\[\d*\]\s*:\s*)"[^"]*"', info_sub, text, flags=re.M)

    def fb_sub(m):
        kind, path = m.group(2), m.group(3)
        if kind in OWN:
            path = OWN[kind]
        elif path.startswith(kind + "/") or not path.startswith("/"):
            path = token_re(donor).sub(TOKEN, path)
        return f'{m.group(1)}"{kind}|{path}"'
    text = re.sub(r'(^\s*fallback\s*\[\d*\]\s*:\s*)"([\w]+)\|([^"]+)"', fb_sub, text, flags=re.M)

    # rename remaining donor tokens except cameras
    text = rename(text, donor)
    header = ("// Generated by pull_vanilla.py from vanilla truck '%s'.\n"
              "// Check info[] order against the current accessory_truck_data wiki page.\n" % donor)
    write(out_dir / "data.sii", header + text)

    # make sure every relative fallback target exists in the mod
    missing = []
    for kind, path in re.findall(r'fallback\s*\[\d*\]\s*:\s*"(\w+)\|([^"]+)"', text):
        if not path.startswith("/"):
            if not (out_dir / path).exists():
                src = donor_dir / token_re(TOKEN).sub(donor, path)
                if src.exists():
                    write(out_dir / path, rename(read(src), donor))
                else:
                    missing.append(f"{kind}|{path}")
    return missing


def fill_placeholders(donor_dir: Path, out_dir: Path):
    ph = re.compile(r"^[ \t]*// @@DONOR_LINES:(\w+):(\w+)@@[ \t]*$", re.M)
    report = []
    for kind, own_rel in OWN.items():
        f = out_dir / own_rel
        if not f.exists():
            continue
        text = read(f)
        donor_files = sorted((donor_dir / kind).glob("*.sii"))

        def sub(m):
            folder, attr = m.group(1), m.group(2)
            cands = sorted((donor_dir / folder).glob("*.sii")) if folder != kind else donor_files
            for c in cands:
                ctext = read(c)
                lines = attr_lines(ctext, attr)
                incs = []
                if attr == "sounds":
                    for inc in re.findall(r'@include\s+"([^"]+)"', ctext):
                        if "sound" in inc.lower():
                            src = c.parent / inc
                            if src.exists():
                                shutil.copy2(src, f.parent / Path(inc).name)
                                incs.append(f'@include "{Path(inc).name}"')
                if lines or incs:
                    report.append(f"{own_rel}: {attr} <- {c.name}")
                    # @include must sit outside the unit in some files; keep it inline-
                    # SCS includes are textual so inline works where the donor had it inline
                    return "\n".join(["\t" + l for l in lines] + incs)
            report.append(f"{own_rel}: no donor '{attr}' found (left empty)")
            return f"\t// (donor had no {attr})"
        write(f, ph.sub(sub, text))
    return report


def build_dealer(base: Path, mod: Path, donor: str, dealer_dir: str):
    root = base / "def" / "vehicle" / dealer_dir
    if not root.exists():
        return None
    needle = f"/def/vehicle/truck/{donor}/data.sii"
    cands = [p for p in root.rglob("*.sii") if needle in read(p)]
    if not cands:
        return None
    src = min(cands, key=lambda p: len(read(p)))  # simplest config = fewest accessories
    text = read(src)
    out_truck = mod / "def/vehicle/truck" / TOKEN

    dropped = set()
    units = split_units(text)
    new_text = text
    for typ, name, body, s, e in reversed(units):
        m = re.search(r'data_path\s*:\s*"([^"]+)"', body)
        if not m:
            continue
        path = m.group(1)
        pre = f"/def/vehicle/truck/{donor}/"
        if not path.startswith(pre):
            continue  # wheels/tyres/shared parts stay vanilla
        rel = path[len(pre):]
        folder = rel.split("/")[0]
        if rel == "data.sii":
            newp = f"/def/vehicle/truck/{TOKEN}/data.sii"
        elif folder in OWN:
            newp = f"/def/vehicle/truck/{TOKEN}/{OWN[folder]}"
        elif folder == "accessory" or not (out_truck / rel).exists():
            if folder == "paint_job":
                pj = sorted((out_truck / "paint_job").glob("*.sii"))
                if pj:
                    newp = f"/def/vehicle/truck/{TOKEN}/paint_job/{pj[0].name}"
                    new_body = body.replace(path, newp)
                    new_text = new_text[:s] + new_body + new_text[e:]
                    continue
            dropped.add(name)
            new_text = new_text[:s] + new_text[e:]
            continue
        else:
            newp = f"/def/vehicle/truck/{TOKEN}/{rel}"
        new_text = new_text[:s] + body.replace(path, newp) + new_text[e:]

    # Some dealer configs list the donor's files directly on accessories[] /
    # truck: lines instead of using accessory_data units with data_path.
    # Map those the same way; drop lines whose target does not exist in the mod.
    pre = f"/def/vehicle/truck/{donor}/"

    def map_inline(line: str):
        m = re.search(re.escape(pre) + r'([\w./-]+\.sii)', line)
        if not m:
            return line
        rel = m.group(1)
        folder = rel.split("/")[0]
        if rel == "data.sii":
            newp = f"/def/vehicle/truck/{TOKEN}/data.sii"
        elif folder in OWN:
            newp = f"/def/vehicle/truck/{TOKEN}/{OWN[folder]}"
        elif folder == "paint_job":
            pj = sorted((out_truck / "paint_job").glob("*.sii"))
            if not pj:
                return None
            newp = f"/def/vehicle/truck/{TOKEN}/paint_job/{pj[0].name}"
        elif (out_truck / rel).exists():
            newp = f"/def/vehicle/truck/{TOKEN}/{rel}"
        else:
            dropped.add(rel)
            return None  # donor-only accessory: not in the bus
        return line.replace(pre + rel, newp)

    if pre in new_text:
        kept = []
        for line in new_text.split("\n"):
            out = map_inline(line) if pre in line else line
            if out is not None:
                kept.append(out)
        new_text = "\n".join(kept)

    # remove references to dropped accessory units
    for name in dropped:
        new_text = re.sub(r"^\s*accessories\s*\[\d*\]\s*:\s*" + re.escape(name) + r"\s*$\n?",
                          "", new_text, flags=re.M)
    # renumber accessories[N] if explicitly indexed
    k = [0]

    def renum(m):
        r = f"{m.group(1)}accessories[{k[0]}]:"
        k[0] += 1
        return r
    if re.search(r"accessories\[\d+\]", new_text):
        new_text = re.sub(r"(^\s*)accessories\[\d+\]\s*:", renum, new_text, flags=re.M)
    # unique unit names (avoid clashing with the vanilla dealer entry)
    new_text = token_re(donor).sub(TOKEN, new_text)
    new_text = re.sub(r"(^\s*vehicle\s*:\s*)([\w.]+)", lambda m: m.group(1) + m.group(2) + ".gsrtc",
                      new_text, count=1, flags=re.M)
    dst = mod / "def/vehicle" / dealer_dir / BRAND / f"{MODEL}_std.sii"
    write(dst, f"// Generated by pull_vanilla.py from {src.relative_to(base)}\n" + new_text)
    return dst, sorted(dropped)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="folder with extracted def.scs (contains def/)")
    ap.add_argument("--donor", help="vanilla truck folder name, e.g. renault.t")
    ap.add_argument("--mod", default=str(Path(__file__).resolve().parent.parent / "mod_src"))
    ap.add_argument("--list", action="store_true", help="list donor trucks and exit")
    ap.add_argument("--force", action="store_true", help="overwrite previously pulled files")
    a = ap.parse_args()

    base, mod = Path(a.base), Path(a.mod)
    trucks = base / "def/vehicle/truck"
    if not trucks.exists():
        sys.exit(f"Not found: {trucks}  (extract def.scs with SCS Extractor first)")
    if a.list or not a.donor:
        print("Donor trucks available:")
        for p in sorted(trucks.iterdir()):
            if (p / "data.sii").exists():
                print("  ", p.name)
        # Vehicles defined outside def/vehicle/truck (e.g. from a DLC such as Coaches, if it
        # uses its own folder) are listed for information only: this kit defines the bus as a
        # truck, so it can only take a donor from def/vehicle/truck.
        others = [(k.name, p.name) for k in sorted((base / "def/vehicle").iterdir())
                  if k.is_dir() and k.name != "truck"
                  for p in sorted(k.iterdir()) if p.is_dir() and (p / "data.sii").exists()]
        if others:
            print("\nOther vehicles with data.sii (not usable as donor here):")
            for kind, name in others:
                print(f"   {kind}/{name}")
        return
    donor_dir = trucks / a.donor
    if not (donor_dir / "data.sii").exists():
        sys.exit(f"No data.sii in {donor_dir}. Use --list.")

    out_dir = mod / "def/vehicle/truck" / TOKEN
    print(f"Donor: {a.donor}  ->  {out_dir}")
    copied = copy_support_folders(donor_dir, out_dir, a.donor, a.force)
    print(f"  copied {len(copied)} support files ({', '.join(sorted({str(c.parts[0]) for c in copied}))})")
    missing = build_data_sii(donor_dir, out_dir, a.donor)
    print("  wrote data.sii")
    for m in missing:
        print("  ! fallback target missing:", m)
    for line in fill_placeholders(donor_dir, out_dir):
        print("  ", line)
    for dd in ("truck_dealer", "truck_dealer_uk"):
        res = build_dealer(base, mod, a.donor, dd)
        if res:
            dst, dropped = res
            print(f"  dealer entry: {dst.relative_to(mod)} (dropped {len(dropped)} donor-only accessories)")
        elif dd == "truck_dealer":
            print("  ! no dealer config found for donor; copy one by hand (see README)")
    print("\nDone. Next: python build_scs.py --check")


if __name__ == "__main__":
    main()
