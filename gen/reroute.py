"""Di lai mot so net bang Freerouting tren ban da xong: go day cac net nay, khoa moi day khac, xuat DSN,
chay Freerouting, nap SES (KiCad giu day khoa), mo khoa lai.

  "C:\Program Files\KiCad\10.0\bin\python.exe" gen/reroute.py <freerouting.jar> <net> [<net> ...]
"""
import os
import subprocess
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import PCB  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DSN = os.path.join(HERE, "routing", "rr.dsn")
SES = os.path.join(HERE, "routing", "rr.ses")


def main():
    jar, nets = sys.argv[1], set(sys.argv[2:])
    b = pcbnew.LoadBoard(PCB)
    # vung cho phep Freerouting do/di lai day khac: bbox cac pad cua net can di + MARGIN
    M = pcbnew.FromMM(float(os.environ.get("MARGIN", "5")))
    xs, ys = [], []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() in nets:
                xs.append(p.GetPosition().x)
                ys.append(p.GetPosition().y)
    x0, x1, y0, y1 = min(xs) - M, max(xs) + M, min(ys) - M, max(ys) + M

    def inside(q):
        return x0 <= q.x <= x1 and y0 <= q.y <= y1
    was_locked = set()
    for t in list(b.GetTracks()):
        if t.GetNetname() in nets:
            b.RemoveNative(t)
        elif t.IsLocked():
            was_locked.add(t.m_Uuid.AsString())
        elif t.GetClass() == "PCB_VIA" or not (inside(t.GetStart()) and inside(t.GetEnd())):
            t.SetLocked(True)          # via khau GND + day ngoai vung: co dinh
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("export dsn:", pcbnew.ExportSpecctraDSN(b, DSN))
    subprocess.run(["java", "-jar", jar, "-de", DSN, "-do", SES, "-mp", "10", "--gui.enabled=false"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("import ses:", pcbnew.ImportSpecctraSES(b, SES))
    for t in b.GetTracks():
        if t.m_Uuid.AsString() not in was_locked:
            t.SetLocked(False)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    print("unrouted:", b.GetConnectivity().GetUnconnectedCount(True))
    pcbnew.SaveBoard(PCB, b)


if __name__ == "__main__":
    main()
