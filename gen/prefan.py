"""Fanout truoc khi di day: moi pad SMD cua GND / COM_OUT duoc dat san 1 via (0.6/0.3) sat ben + doan day ngan,
khoa lai (Freerouting coi la co dinh, KiCad giu lai khi nap SES). Nho vay tu decoupling / shunt nam o vung day
dac van noi duoc xuong vung dong mat kia, khong bi day net khac vay kin.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/prefan.py gen/placed.kicad_pcb
"""
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import free_spot, obstacles  # noqa: E402

NETS = ("GND", "/16 ngo ra transistor/COM_OUT")
VIA_D, DRILL, TW, CLR = 0.6, 0.3, 0.3, 0.3
T, MM = pcbnew.ToMM, pcbnew.FromMM


def place(path, ban):
    b = pcbnew.LoadBoard(path)
    obs = obstacles(b)
    stubbed = set()      # pad da co doan day khoa (lan chay truoc)
    for t in b.GetTracks():
        if t.IsLocked() and t.GetClass() == "PCB_TRACK" and t.GetNetname() in NETS:
            stubbed.add((t.GetStart().x, t.GetStart().y))
    lobs = {L: obstacles(b, L) for L in (pcbnew.F_Cu, pcbnew.B_Cu)}
    vias = []
    done = fail = 0
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() not in NETS or pad.GetDrillSize().x > 0:
                continue
            net = pad.GetNetname()
            L = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            px, py = T(pad.GetPosition().x), T(pad.GetPosition().y)
            bb = pad.GetBoundingBox()
            hw = max(T(bb.GetWidth()), T(bb.GetHeight())) / 2
            # da co via cung net sat pad -> bo qua
            if (pad.GetPosition().x, pad.GetPosition().y) in stubbed:
                continue
            if any(n == net and math.hypot(x - px, y - py) < hw + 0.9 for x, y, n in vias):
                continue
            ok = False
            for tw, clr in ((TW, CLR), (0.25, 0.21)):     # du phong cho chan QFP buoc 0.5mm
              if ok:
                  break
              for rad in [hw + VIA_D / 2 + 0.3 + 0.15 * k for k in range(10)]:
                for k in range(32):
                    a = 2 * math.pi * k / 32
                    x, y = px + rad * math.cos(a), py + rad * math.sin(a)
                    if any(math.hypot(x - bx, y - by) < 0.25 for bx, by in ban) or                             not free_spot(obs, x, y, VIA_D / 2, net, clr=clr):
                        continue
                    n = max(2, int(rad / 0.1))
                    if not all(free_spot(lobs[L], px + (x - px) * s / n, py + (y - py) * s / n, tw / 2, net, clr=clr)
                               for s in range(n + 1)):
                        continue
                    ni = b.FindNet(net)
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                    v.SetWidth(MM(VIA_D))
                    v.SetDrill(MM(DRILL))
                    v.SetNet(ni)
                    v.SetLocked(True)
                    b.Add(v)
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(pad.GetPosition())
                    t.SetEnd(v.GetPosition())
                    t.SetWidth(MM(tw))
                    t.SetLayer(L)
                    t.SetNet(ni)
                    t.SetLocked(True)
                    b.Add(t)
                    for o in (obs, lobs[pcbnew.F_Cu], lobs[pcbnew.B_Cu]):
                        o.append(("c", x, y, VIA_D / 2, net))
                    for o in (obs, lobs[L]):
                        o.append(("s", px, py, x, y, tw / 2, net))
                    vias.append((x, y, net))
                    ok = True
                    break
                if ok:
                    break
            if ok:
                done += 1
            else:
                fail += 1
                print("  khong dat duoc via:", fp.GetReference(), pad.GetNumber())
    pcbnew.SaveBoard(path, b)
    print("prefan vias:", done, "that bai:", fail)


def main():
    """Dat via, DRC kiem tra, go via/day gay loi khoang cach va cam vi tri do, lap lai."""
    import json
    import subprocess
    path = sys.argv[1]
    ban = []
    for _ in range(5):
        place(path, ban)
        out = path + ".drc.json"
        subprocess.run([os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe"), "pcb", "drc", "--format",
                        "json", "-o", out, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(out, encoding="utf8"))
        os.remove(out)
        bad = {i["uuid"] for v in d["violations"]
               if v["type"] in ("clearance", "hole_clearance", "shorting_items", "copper_edge_clearance")
               for i in v["items"]}
        b = pcbnew.LoadBoard(path)
        rm = [t for t in b.GetTracks() if t.IsLocked() and t.GetNetname() in NETS and t.m_Uuid.AsString() in bad]
        if not rm:
            break
        for t in rm:
            if t.GetClass() == "PCB_VIA":
                ban.append((T(t.GetPosition().x), T(t.GetPosition().y)))
                # go ca doan day noi toi via
                for s in list(b.GetTracks()):
                    if s.GetClass() == "PCB_TRACK" and s.IsLocked() and s.GetEnd() == t.GetPosition():
                        b.RemoveNative(s)
            else:
                ban.append((T(t.GetEnd().x), T(t.GetEnd().y)))
                for v in list(b.GetTracks()):
                    if v.GetClass() == "PCB_VIA" and v.GetPosition() == t.GetEnd():
                        b.RemoveNative(v)
            if t in list(b.GetTracks()):
                b.RemoveNative(t)
        print("  go", len(rm), "doi tuong loi DRC")
        pcbnew.SaveBoard(path, b)


if __name__ == "__main__":
    main()
