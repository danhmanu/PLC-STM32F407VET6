"""Di day GND/COM_OUT bang Freerouting tren ban da di day xong (thay vi coi la plane), de noi cac pad/dao dong
bi ket ma via khau khong toi duoc. Vung dong GND/COM_OUT duoc go khoi DSN; day/via hien co giu nguyen.

  "C:\Program Files\KiCad\10.0\bin\python.exe" gen/gnd_route.py export gen/routing/gnd.dsn
  java -jar freerouting-2.4.1.jar -de gen/routing/gnd.dsn -do gen/routing/gnd.ses -mp 10 --gui.enabled=false
  "C:\Program Files\KiCad\10.0\bin\python.exe" gen/gnd_route.py import gen/routing/gnd.ses
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import PCB  # noqa: E402

NETS = ("GND", "/16 ngo ra transistor/COM_OUT")


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    b = pcbnew.LoadBoard(PCB)
    if cmd == "export":
        for z in list(b.Zones()):
            if not z.GetIsRuleArea() and z.GetNetname() in NETS:
                b.RemoveNative(z)
        print("export dsn:", pcbnew.ExportSpecctraDSN(b, path))
    else:
        print("import ses:", pcbnew.ImportSpecctraSES(b, path))
        # xoa doan treo
        for _ in range(3):
            b.BuildConnectivity()
            c = b.GetConnectivity()
            dang = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and c.TestTrackEndpointDangling(t, False)]
            for t in dang:
                b.RemoveNative(t)
            if not dang:
                break
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.BuildConnectivity()
        print("unrouted:", b.GetConnectivity().GetUnconnectedCount(True))
        pcbnew.SaveBoard(PCB, b)


if __name__ == "__main__":
    main()
