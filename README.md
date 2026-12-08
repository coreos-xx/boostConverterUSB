# boostConverterUSB

A small USB-powered 5 V → 12 V boost converter based on the Analog Devices **LT8364**, designed in KiCad 9. This is board revision v1.0. It has been fabricated and assembled at JLCPCB from the files in `jlcpcb/`, and it works.

A shorter variant with a pin-header input instead of the USB plug is at https://github.com/coreos-xx/boostConverter.

- **Input:** 5 V from a USB-A plug (J1), protected by a 1.5 A resettable (PPTC) fuse (F1) and an LC input filter.
- **Output:** ≈12 V on J2 (2-pin, 2.00 mm header, marked `+ -`). The output is set by R1/R2: 1.6 V × (1 + 1 MΩ / 154 kΩ) ≈ 12.0 V. It is filtered through a ferrite bead (FB1).
- **Mode jumper (JP1):** a 3-pad solder jumper on the LT8364 SYNC/MODE pin. As delivered, pads 1–2 are bridged, which ties SYNC/MODE to GND through 100 kΩ (R8). To tie it to INTVCC instead, cut that bridge and solder pads 2–3.
- **Board:** about 40 × 15 mm, 2 layers. All parts are SMD on the top side except the output header.

## Files

| Path | What |
|---|---|
| `boostConverter.kicad_pro` / `.kicad_sch` / `.kicad_pcb` | KiCad project, schematic and PCB |
| `libs/` | LT8364 symbol, footprint and 3D model (from SnapEDA) |
| `libs/jlcpcb.pretty`, `libs/jlcpcb.3dshapes` | Footprints and 3D models for C6, D1, J1, L1 and L2 (from EasyEDA/LCSC, via easyeda2kicad) |
| `jlcpcb/boostConverter_gerbers.zip` | Gerbers + drill files |
| `jlcpcb/boostConverter_bom.csv` | BOM with LCSC part numbers |
| `jlcpcb/boostConverter_cpl.csv` | Pick-and-place (SMD parts only) |
| `jlcpcb/make_jlcpcb.py` | Regenerates the three files above from the PCB |

## Ordering at JLCPCB

1. Upload `jlcpcb/boostConverter_gerbers.zip`.
2. Enable PCB Assembly (top side) and upload the BOM and CPL files.
3. Check the part rotations in the assembly preview.
4. Hand-solder the J2 header after delivery. It is not in the BOM or CPL.

## Regenerating the fabrication files

After you change the PCB, save it in KiCad and run:

```sh
python3 jlcpcb/make_jlcpcb.py
```

This needs `kicad-cli` (KiCad 9). LCSC part numbers are set in the script.
