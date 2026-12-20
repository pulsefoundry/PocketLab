from pathlib import Path
import json
W=Path(__file__).resolve().parent
ROOT=W.parent
O=ROOT/"hardware"
name="PocketLab-Main-R1"
data=json.loads((W/"inputs/design-data.json").read_text())
P=data["parts"]; MUX=data["mux"]
