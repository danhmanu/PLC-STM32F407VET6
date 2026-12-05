"""Noi cac cum GND con ho voi dong GND chinh bang duong 2 mat: BFS tren lop cua pad ho -> via -> BFS tren lop
kia toi dong chinh (pad / day / via / dao vung dong thuoc cum lon nhat). Dung khi Freerouting va via khau
khong toi duoc (pad bi day net khac vay kin tren 1 mat).

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/bridge.py [board.kicad_pcb]
"""
import os
import sys
from collections import deque

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import PCB, free_spot, obstacles  # noqa: E402
from islands import orphans  # noqa: E402

T, MM = pcbnew.ToMM, pcbnew.FromMM
LAY = (pcbnew.F_Cu, pcbnew.B_Cu)
NB = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
MADE = {}          # uuid doi tuong moi -> pad ho (de go ca cau noi neu DRC bao loi)


def _local(obs, x, y, R):
    """Cac vat can nam trong hop (x +- R, y +- R)."""
    out = []
    for o in obs:
        if o[0] == "c":
            if abs(o[1] - x) < R + o[3] and abs(o[2] - y) < R + o[3]:
                out.append(o)
        elif min(o[1], o[3]) - o[5] < x + R and max(o[1], o[3]) + o[5] > x - R and                 min(o[2], o[4]) - o[5] < y + R and max(o[2], o[4]) + o[5] > y - R:
            out.append(o)
    return out


class Grid:
    """Chi muc luoi 1mm cho vat can: moi o chua cac vat can co the cham diem trong o (da cong le PAD mm)."""
    PAD = 1.2

    def __init__(self, obs):
        import math
        self.f = math.floor
        self.cells = {}
        for o in obs:
            self.add(o)

    def add(self, o):
        if o[0] == "c":
            x0, x1, y0, y1 = o[1] - o[3], o[1] + o[3], o[2] - o[3], o[2] + o[3]
        else:
            x0, x1 = min(o[1], o[3]) - o[5], max(o[1], o[3]) + o[5]
            y0, y1 = min(o[2], o[4]) - o[5], max(o[2], o[4]) + o[5]
        f = self.f
        for i in range(f(x0 - self.PAD), f(x1 + self.PAD) + 1):
            for j in range(f(y0 - self.PAD), f(y1 + self.PAD) + 1):
                self.cells.setdefault((i, j), []).append(o)

    def free(self, x, y, r, net, clr):
        return free_spot(self.cells.get((self.f(x), self.f(y)), ()), x, y, r, net, clr=clr)


def main_copper(b, net, main, isl):
    """Ham on_main(layer, x, y): diem (mm) nam tren dong thuoc cum chinh cua net."""
    pads = {L: [] for L in LAY}
    segs = {L: [] for L in LAY}
    vias = []
    mp = {(n[1], n[2]) for n in main if n[0] == "p"}
    mt = {n[2] for n in main if n[0] == "t"}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if (fp.GetReference(), p.GetNumber()) in mp:
                bb = p.GetBoundingBox()
                for L in LAY:
                    if p.IsOnLayer(L):
                        pads[L].append((T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom())))
    for t in b.GetTracks():
        if t.m_Uuid.AsString() not in mt:
            continue
        if t.GetClass() == "PCB_VIA":
            vias.append((T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetWidth(pcbnew.F_Cu)) / 2))
        else:
            segs[t.GetLayer()].append((T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y),
                                       T(t.GetWidth()) / 2))
    zs = {L: [] for L in LAY}
    for (L, p, i) in isl:
        if ("z", L, i) in main:
            zs[L].append((p, i))

    def seg_d(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        q = dx * dx + dy * dy
        u = 0 if q == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / q))
        return ((px - ax - u * dx) ** 2 + (py - ay - u * dy) ** 2) ** 0.5

    def on_main(L, x, y):
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in pads[L]):
            return True
        if any((x - vx) ** 2 + (y - vy) ** 2 <= r * r for vx, vy, r in vias):
            return True
        if any(seg_d(x, y, *s[:4]) <= s[4] for s in segs[L]):
            return True
        v = pcbnew.VECTOR2I(MM(x), MM(y))
        for p, i in zs[L]:
            if p.Outline(i).PointInside(v) and not any(p.Hole(i, h).PointInside(v) for h in range(p.HoleCount(i))):
                return True
        return False
    return on_main


def bfs(starts, ok, R, cx, cy, step):
    prev = {s: None for s in starts}
    q = deque(starts)
    while q:
        c = q.popleft()
        for d in NB:
            n = (c[0] + d[0], c[1] + d[1])
            if n in prev or (n[0] * step) ** 2 + (n[1] * step) ** 2 > R * R:
                continue
            if ok(c, n):
                prev[n] = c
                q.append(n)
    return prev


def chain(prev, c):
    out = [c]
    while prev[out[-1]] is not None:
        out.append(prev[out[-1]])
    return out


def simplify(path):
    if len(path) < 3:
        return path
    pts = [path[0]]
    for i in range(1, len(path) - 1):
        d0 = (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
        d1 = (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
        if d0 != d1:
            pts.append(path[i])
    pts.append(path[-1])
    return pts


def bridge(b, netname="GND", via_d=0.5, drill=0.3, tw=0.2, step=0.1, R=6.0, clr=0.26, skip=()):
    net = b.FindNet(netname)
    obs = Grid(obstacles(b))
    lobs = {L: Grid(obstacles(b, L)) for L in LAY}
    gs, isl = orphans(b, netname, full=True)
    on_main = main_copper(b, netname, set(gs[0]), isl)
    done = 0

    def try_pad(pn):
        return _bridge_pad(b, net, netname, obs, lobs, on_main, pn, via_d, drill, tw, step, R, clr)
    for g in gs[1:]:
        for pn in [n for n in g if n[0] == "p" and n not in skip]:
            if try_pad(pn):
                done += 1
                break
        else:
            print("  khong noi duoc:", [n[1:] for n in g if n[0] == "p"])
    return done


def _bridge_pad(b, net, netname, obs, lobs, on_main, pn, via_d, drill, tw, step, R, clr):
    if True:
        pad = b.FindFootprintByReference(pn[1]).FindPadByNumber(pn[2])
        L = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        L2 = pcbnew.B_Cu if L == pcbnew.F_Cu else pcbnew.F_Cu
        px, py = T(pad.GetPosition().x), T(pad.GetPosition().y)
        lo, la = lobs, obs

        def xy(c):
            return px + c[0] * step, py + c[1] * step

        def okf(layer):
            def ok(c, n):
                (x, y), (x2, y2) = xy(c), xy(n)
                return lo[layer].free(x2, y2, tw / 2, netname, clr) and \
                    lo[layer].free((x + x2) / 2, (y + y2) / 2, tw / 2, netname, clr)
            return ok
        A = bfs([(0, 0)], okf(L), R, px, py, step)
        # mat cung lop: cham dong chinh ngay tren lop cua pad?
        best = None
        for c in A:
            if on_main(L, *xy(c)):
                k = len(chain(A, c))
                if best is None or k < best[0]:
                    best = (k, c, None, None)
        if best is None:
            n_side = int(R / step)
            starts = [(i, j) for i in range(-n_side, n_side + 1) for j in range(-n_side, n_side + 1)
                      if (i * step) ** 2 + (j * step) ** 2 <= R * R and on_main(L2, *xy((i, j)))
                      and lo[L2].free(*xy((i, j)), tw / 2, netname, clr)]
            Bp = bfs(starts, okf(L2), R, px, py, step)
            for c in A:
                if c in Bp and la.free(*xy(c), via_d / 2, netname, clr):
                    k = len(chain(A, c)) + len(chain(Bp, c))
                    if best is None or k < best[0]:
                        best = (k, c, Bp, None)
        if best is None:
            return False
        _, c, Bp, _ = best
        items = []

        def track(path, layer):
            for a, e in zip(path, path[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(pcbnew.VECTOR2I(MM(xy(a)[0]), MM(xy(a)[1])))
                t.SetEnd(pcbnew.VECTOR2I(MM(xy(e)[0]), MM(xy(e)[1])))
                t.SetWidth(MM(tw))
                t.SetLayer(layer)
                t.SetNet(net)
                b.Add(t)
                MADE[t.m_Uuid.AsString()] = pn
                items.append(("s", *xy(a), *xy(e), tw / 2, netname, layer))
        track(simplify(chain(A, c)[::-1]), L)
        if Bp is not None:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(MM(xy(c)[0]), MM(xy(c)[1])))
            v.SetWidth(MM(via_d))
            v.SetDrill(MM(drill))
            v.SetNet(net)
            b.Add(v)
            MADE[v.m_Uuid.AsString()] = pn
            for o in (obs, lobs[L], lobs[L2]):
                o.add(("c", *xy(c), via_d / 2, netname))
            track(simplify(chain(Bp, c)), L2)
        for it in items:
            for o in (obs, lobs[it[-1]]):
                o.add(it[:-1])
        print("  noi:", pn[1:], "2 mat" if Bp is not None else "1 mat")
        return True


def drc_bad(path):
    """uuid cac doi tuong dong dinh loi DRC (clearance/hole/kich thuoc)."""
    import json
    import subprocess
    out = path + ".drc.json"
    subprocess.run([os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe"), "pcb", "drc", "--format", "json",
                    "-o", out, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.load(open(out, encoding="utf8"))
    os.remove(out)
    bad = set()
    for v in d["violations"]:
        if v["type"] in ("clearance", "hole_clearance", "drill_out_of_range", "via_diameter", "shorting_items",
                         "tracks_crossing", "copper_edge_clearance", "track_width", "annular_width"):
            bad |= {i["uuid"] for i in v["items"]}
    return bad


def main():
    """Noi cau, chay DRC, go cac cau gay loi roi thu lai (bo qua pad do)."""
    path = sys.argv[1] if len(sys.argv) > 1 else PCB
    # NETS="net1;net2" (mac dinh GND), R = ban kinh tim duong (mm), STEP = buoc luoi (mm)
    nets = os.environ.get("NETS", "GND").split(";")
    R = float(os.environ.get("R", "6"))
    step = float(os.environ.get("STEP", "0.1"))
    skip = set()
    for it in range(4):
        b = pcbnew.LoadBoard(path)
        MADE.clear()
        n = sum(bridge(b, netname=nn, R=R, step=step, clr=float(os.environ.get("CLR", "0.26")), skip=skip)
                for nn in nets)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(path, b)
        if not n:
            break
        bad = {MADE[u] for u in drc_bad(path) if u in MADE}
        if not bad:
            break
        print("  go cau loi DRC:", sorted(p[1:] for p in bad))
        for t in list(b.GetTracks()):
            if MADE.get(t.m_Uuid.AsString()) in bad:
                b.RemoveNative(t)
        skip |= bad
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(path, b)
    b = pcbnew.LoadBoard(path)
    b.BuildConnectivity()
    print("unrouted:", b.GetConnectivity().GetUnconnectedCount(True))


if __name__ == "__main__":
    main()
