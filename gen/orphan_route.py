"""Noi cac cum GND/COM_OUT con ho sau finish.py bang Freerouting (chi di cac duong con thieu).

Cach lam: tren ban tam, moi cum ho lay 1 pad va 1 via GND gan nhat thuoc cum chinh, gan chung vao net tam
"ORPH_k"; khoa moi day da co; xuat DSN -> Freerouting -> nap SES vao ban tam -> chep day/via cua net ORPH_k
sang ban that voi net goc. Cuoi cung fill lai vung dong.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/orphan_route.py <freerouting.jar>
"""
import os
import subprocess
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import PCB  # noqa: E402
from islands import orphans  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NETS = ["GND", "/16 ngo ra transistor/COM_OUT"]
TMP = os.path.join(HERE, "routing", "orph.kicad_pcb")
DSN = os.path.join(HERE, "routing", "orph.dsn")
SES = os.path.join(HERE, "routing", "orph.ses")


def plan(b):
    """[(net goc, (ref, pad), (ref, pad) dich)] cho moi cum ho; dich = pad gan nhat thuoc cum chinh."""
    out = []
    for net in NETS:
        groups = orphans(b, net)
        bad = {n[1:] for g in groups for n in g if n[0] == "p"}
        main = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == net
                and (fp.GetReference(), p.GetNumber()) not in bad]
        for g in groups:
            pads = [n for n in g if n[0] == "p"]
            if not pads:
                continue
            p = b.FindFootprintByReference(pads[0][1]).FindPadByNumber(pads[0][2]).GetPosition()
            q = min(main, key=lambda t: (t.GetPosition() - p).EuclideanNorm())
            main.remove(q)          # moi pad dich chi dung cho 1 net tam
            out.append((net, pads[0][1:], (q.GetParentFootprint().GetReference(), q.GetNumber())))
    return out


def main():
    jar = sys.argv[1]
    b = pcbnew.LoadBoard(PCB)
    jobs = plan(b)
    print("cum ho:", len(jobs))
    if not jobs:
        return
    # ban tam
    pcbnew.SaveBoard(TMP, b)
    t = pcbnew.LoadBoard(TMP)
    for k, (net, (ref, num), vu) in enumerate(jobs):
        ni = pcbnew.NETINFO_ITEM(t, "ORPH_%d" % k)
        t.Add(ni)
        t.FindFootprintByReference(ref).FindPadByNumber(num).SetNet(ni)
        t.FindFootprintByReference(vu[0]).FindPadByNumber(vu[1]).SetNet(ni)
    pcbnew.ZONE_FILLER(t).Fill(t.Zones())
    pcbnew.SaveBoard(TMP, t)
    print("export dsn:", pcbnew.ExportSpecctraDSN(t, DSN))
    # cho phep Freerouting do/di lai day khac (rip-up) de mo duong cho cac net tam
    subprocess.run(["java", "-jar", jar, "-de", DSN, "-do", SES, "-mp", "6", "--gui.enabled=false"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t = pcbnew.LoadBoard(TMP)
    print("import ses:", pcbnew.ImportSpecctraSES(t, SES))
    for k, (net, (ref, num), vu) in enumerate(jobs):
        g = t.FindNet(net)
        t.FindFootprintByReference(ref).FindPadByNumber(num).SetNet(g)
        t.FindFootprintByReference(vu[0]).FindPadByNumber(vu[1]).SetNet(g)
        for tr in t.GetTracks():
            if tr.GetNetname() == "ORPH_%d" % k:
                tr.SetNet(g)
    pcbnew.ZONE_FILLER(t).Fill(t.Zones())
    t.BuildConnectivity()
    print("unrouted:", t.GetConnectivity().GetUnconnectedCount(True))
    pcbnew.SaveBoard(PCB, t)


if __name__ == "__main__":
    main()
