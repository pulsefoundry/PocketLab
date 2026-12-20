# Verification reproduction

The release has already passed these checks. Run on a copy if preserving the original release hashes is important; scripts regenerate report files.

1. Use KiCad 10.0.5 `kicad-cli sch erc --format json --severity-all --exit-code-violations` on `hardware/PocketLab-Main-R1.kicad_sch`.
2. Run `kicad-cli pcb drc --format json --all-track-errors --schematic-parity --severity-all --exit-code-violations` on the PCB. Refill zones before checking if editing the board.
3. Export a fresh schematic netlist with `kicad-cli sch export netlist --format kicadxml --output verification/sch.xml hardware/PocketLab-Main-R1.kicad_sch` from the project root.
4. Run `audit_pins.py` using KiCad's Python with `pcbnew` available. Use the Python interpreter bundled with KiCad when available.
5. Run `extract_drills.py` with the same KiCad Python. Run `check_gerbers.py` with Python and `gerbonara` installed. This release used gerbonara 1.6.3; the script compares every drill/slot with the PCB, the board outline and MCU Gerber/paste details.

`inputs/design-data.json` is the design's expected mapping. It is compared to the actual schematic netlist and PCB pads. The GPIO oracle was separately extracted from the HPM Rev 1.4 datasheet; special/power pin numbers are independently transcribed in `audit_pins.py`. `SDK-Mux-Names.txt` contains macro identifiers extracted from the official HPM6P81 header, not its implementation. Input source hashes and URL are recorded next to them.

The scripts do not perform analog simulation or prove device startup. See `simulation/` and `docs/Simulation-Report.md` for the separately run SPICE cases.
