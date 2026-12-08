#!/usr/bin/env python3
"""Generate JLCPCB order files (gerber zip, BOM, CPL) from boostConverter.kicad_pcb.

Run from anywhere:  python3 make_jlcpcb.py
Re-run after every PCB change (save the board in KiCad first).

- Gerbers + Excellon drills (PTH/NPTH separate), Protel extensions, absolute origin.
- Slotted holes (USB-A connector J1) are written as routed slots, as in the
  order this board was fabricated from.
- CPL: SMD parts only (through-hole J2 is hand-soldered, JP1 is a solder jumper),
  footprint anchor positions, rotation 0..360 -- same as the fabricated order.
- BOM: same SMD parts, LCSC codes from the fabricated JLCPCB order.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "boostConverter.kicad_pcb")
NAME = "boostConverter"

# LCSC / JLCPCB part numbers, from the JLCPCB order this board was fabricated from.
LCSC = {
    "C2": "C69335", "C3": "C69335", "C4": "C69335", "C5": "C69335",  # 4.7uF 25V 0603
    "C6": "C22387965",   # 82uF 35V polymer
    "C7": "C96446",      # 10uF 25V 0603
    "C9": "C52306",      # 22uF 25V 1210
    "C10": "C14663", "C11": "C14663", "C13": "C14663",  # 100nF 50V 0603
    "C12": "C15849", "C16": "C15849",                   # 1uF 0603
    "C14": "C1604",      # 2.2nF 0603
    "C15": "C21120",     # 220nF 0603
    "D1": "C209346",     # DFLS260-7
    "F1": "C883133",     # BHFUSE BSMD1206-150-16V: resettable (PPTC), 1.5A hold / 3A trip, 1206
    "FB1": "C139168",    # ferrite bead 0805
    "J1": "C2681564",    # USB-A plug, SMD
    "L1": "C39846861",   # 10uH
    "L2": "C7433092",    # 2.2uH
    "R1": "C22935",      # 1M
    "R2": "C22881",      # 154k
    "R4": "C25809",      # 121k
    "R5": "C2960862",    # 22.1k
    "R8": "C25803",      # 100k
    "U1": "C673783",     # LT8364EMSE#TRPBF
}

# BOM comment text where the fitted part differs from the value in the schematic/PCB.
BOM_COMMENT = {
    "F1": "1.5A PPTC 16V",  # schematic value is still "2A PPTC"
}

LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"


def run(*args):
    r = subprocess.run(["kicad-cli", *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"kicad-cli {' '.join(args[:3])} failed:\n{r.stdout}\n{r.stderr}")


def natural(ref):
    i = len(ref.rstrip("0123456789"))
    return (ref[:i], int(ref[i:] or 0))


def main():
    out_zip = os.path.join(HERE, f"{NAME}_gerbers.zip")
    out_bom = os.path.join(HERE, f"{NAME}_bom.csv")
    out_cpl = os.path.join(HERE, f"{NAME}_cpl.csv")

    with tempfile.TemporaryDirectory() as tmp:
        g = os.path.join(tmp, "gerbers")
        os.mkdir(g)
        run("pcb", "export", "gerbers", "--no-x2", "--subtract-soldermask", "-l", LAYERS, "-o", g + "/", PCB)
        run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
            "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
            "--excellon-oval-format", "route", "--excellon-separate-th",
            "--generate-map", "--map-format", "gerberx2", "-o", g + "/", PCB)
        for f in os.listdir(g):
            if f.endswith(".gbrjob"):
                os.remove(os.path.join(g, f))
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(os.listdir(g)):
                z.write(os.path.join(g, f), f)

        pos = os.path.join(tmp, "pos.csv")
        run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front",
            "--smd-only", "-o", pos, PCB)
        with open(pos, newline="") as fh:
            rows = sorted(csv.DictReader(fh), key=lambda r: natural(r["Ref"]))

    missing = [r["Ref"] for r in rows if r["Ref"] not in LCSC]
    if missing:
        sys.exit(f"No LCSC code for: {', '.join(missing)} -- add them to LCSC in this script.")
    unused = sorted(set(LCSC) - {r["Ref"] for r in rows}, key=natural)
    if unused:
        print(f"note: LCSC codes not placed on the board (ignored): {', '.join(unused)}")

    with open(out_cpl, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in rows:
            rot = float(r["Rot"]) % 360
            w.writerow([r["Ref"], f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm",
                        "Top", f"{rot:g}"])

    groups = OrderedDict()
    for r in rows:
        key = (BOM_COMMENT.get(r["Ref"], r["Val"]), r["Package"], LCSC[r["Ref"]])
        groups.setdefault(key, []).append(r["Ref"])
    with open(out_bom, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, pkg, code), refs in sorted(groups.items(), key=lambda kv: natural(kv[1][0])):
            w.writerow([val, ",".join(refs), pkg, code, len(refs)])

    print(f"{len(rows)} SMD parts, {len(groups)} BOM lines")
    print(out_zip, out_bom, out_cpl, sep="\n")


if __name__ == "__main__":
    if not shutil.which("kicad-cli"):
        sys.exit("kicad-cli not found")
    main()
