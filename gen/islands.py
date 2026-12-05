"""Tim cac cum dong GND/COM_OUT khong noi voi cum chinh (union-find hinh hoc)."""
import pcbnew
T, MM = pcbnew.ToMM, pcbnew.FromMM
LAY = (pcbnew.F_Cu, pcbnew.B_Cu)

def orphans(b, net, full=False):
    """Cac cum (list node) khong noi voi cum lon nhat; node pad = ("p", ref, so chan).
    full=True: tra ve (tat ca cum, cum lon nhat dau tien; danh sach dao (layer, polyset, idx))."""
    par = {}
    def f(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    def u(a, c): par[f(a)] = f(c)
    isl = []
    for z in b.Zones():
        if z.GetNetname() != net: continue
        for L in LAY:
            if z.IsOnLayer(L):
                p = z.GetFilledPolysList(L)
                for i in range(p.OutlineCount()):
                    isl.append((L, p, i)); f(("z", L, i))
    def hit(L, x, y):
        v = pcbnew.VECTOR2I(int(x), int(y)); out = []
        for (l, p, i) in isl:
            if l == L and p.Outline(i).PointInside(v) and not any(p.Hole(i, h).PointInside(v) for h in range(p.HoleCount(i))):
                out.append(("z", l, i))
        return out
    pts = []   # (layer, x, y, node) diem dau day / via / pad de noi trung nhau
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetname() != net: continue
            n = ("p", fp.GetReference(), pd.GetNumber()); f(n)
            c = pd.GetPosition(); bb = pd.GetBoundingBox()
            hx, hy = bb.GetWidth() / 2 + MM(0.45), bb.GetHeight() / 2 + MM(0.45)
            for L in LAY:
                if pd.IsOnLayer(L):
                    for dx, dy in ((0, 0), (hx, 0), (-hx, 0), (0, hy), (0, -hy)):
                        for z in hit(L, c.x + dx, c.y + dy): u(n, z)
                    pts.append((L, bb, n))
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        n = ("t", id(t), t.m_Uuid.AsString()); f(n)
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            for L in LAY:
                for z in hit(L, c.x, c.y): u(n, z)
                pts.append((L, pcbnew.BOX2I(c - pcbnew.VECTOR2I(MM(0.3), MM(0.3)), pcbnew.VECTOR2L(MM(0.6), MM(0.6))), n))
        else:
            L = t.GetLayer()
            for q in (t.GetStart(), t.GetEnd()):
                for z in hit(L, q.x, q.y): u(n, z)
                pts.append((L, pcbnew.BOX2I(q - pcbnew.VECTOR2I(MM(0.1), MM(0.1)), pcbnew.VECTOR2L(MM(0.2), MM(0.2))), n))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if pts[i][0] == pts[j][0] and pts[i][1].Intersects(pts[j][1]): u(pts[i][2], pts[j][2])
    groups = {}
    for n in list(par): groups.setdefault(f(n), []).append(n)
    gs = sorted(groups.values(), key=len, reverse=True)
    return (gs, isl) if full else gs[1:]
