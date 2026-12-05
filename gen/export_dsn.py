"""Xuat file Specctra DSN cho Freerouting tu ban da dat linh kien (gen/placed.kicad_pcb).
Them vung dong GND (phia logic) va COM_OUT (phia tai) 2 mat de Freerouting coi la plane, khong di day cho 2 net nay.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/export_dsn.py kicad/freerouting.dsn
  java -jar freerouting-2.4.1.jar -de kicad/freerouting.dsn -do gen/routing/all.ses -mp 30
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/finish.py gen/routing/all.ses
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import ISO_W, ISO_Y, H, W, gnd_zone  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out = sys.argv[1]
    b = pcbnew.LoadBoard(os.path.join(HERE, "placed.kicad_pcb"))
    gnd = b.FindNet("GND")
    com = b.FindNet("/16 ngo ra transistor/COM_OUT")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        gnd_zone(b, layer, gnd, rect=(0.3, ISO_Y + ISO_W / 2, W - 0.3, H - 0.3))
        gnd_zone(b, layer, com, rect=(0.3, 0.3, W - 0.3, ISO_Y - ISO_W / 2), name="COM_OUT_" + b.GetLayerName(layer))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("export dsn:", pcbnew.ExportSpecctraDSN(b, out), out)


if __name__ == "__main__":
    main()
