"""Photo geometry from vanishing-point calibrations (level, vertical-corrected cameras).
World: x east, y north, z up. A camera = dict(f, cx, yh, psi_deg, pos=(x,y,z)). Pixels in 2560-wide full res."""
import json, math, numpy as np
CAL = {  # f, horizon row and (vp_x, world heading of that VP in degrees)
    'p01': dict(f=1193.4, yh=835.3, vp=(-0.4, 90)),
    'p06': dict(f=1747.5, yh=831.3, vp=(4157.2, None)),
    'p17': dict(f=1091.9, yh=846.1, vp=(272.0, None)),
    'p02': dict(f=1181.1, yh=830.2, vp=(2377.8, None)),
    'p05': dict(f=1336.8, yh=861.6, vp=(-529.0, None)),
    'p11': dict(f=1266.5, yh=838.1, vp=(1560.4, None)),
    'p13': dict(f=1643.1, yh=839.3, vp=(2019.7, None)),
    'p14': dict(f=1263.6, yh=872.3, vp=(367.8, None)),
    'p03': dict(f=1356.9, yh=890.9, vp=(2045.8, None)),
}
CX = 1280.0
def psi(name, vp_heading=None):
    c = CAL[name]; x, h = c['vp']
    if vp_heading is not None: h = vp_heading
    a = math.degrees(math.atan((x - CX) / c['f']))
    return h + a     # forward heading (deg from +x, CCW)
def basis(ps):
    p = math.radians(ps)
    F = np.array([math.cos(p), math.sin(p), 0.0]); Rt = np.array([math.sin(p), -math.cos(p), 0.0]); U = np.array([0, 0, 1.0])
    return F, Rt, U
def ray(name, ps, u, v):
    c = CAL[name]; F, Rt, U = basis(ps)
    d = F + Rt * (u - CX) / c['f'] - U * (v - c['yh']) / c['f']
    return d
def hit(name, ps, pos, u, v, axis, value):
    """intersect pixel ray with plane coord[axis]=value; returns world point"""
    d = ray(name, ps, u, v); pos = np.asarray(pos, float)
    t = (value - pos[axis]) / d[axis]
    return pos + t * d
def solve_pos(name, ps, obs):
    """obs: list of (u, v, X, Y, Z) with None for unknown coords. Least squares for camera pos + depths."""
    rows, rhs = [], []
    n = len(obs)
    for i, (u, v, *W) in enumerate(obs):
        d = ray(name, ps, u, v)
        for k in range(3):
            if W[k] is None: continue
            r = np.zeros(3 + n); r[k] = 1; r[3 + i] = d[k]; rows.append(r); rhs.append(W[k])
    sol, *_ = np.linalg.lstsq(np.array(rows), np.array(rhs), rcond=None)
    res = np.array(rows) @ sol - np.array(rhs)
    return sol[:3], float(np.sqrt((res ** 2).mean()))
def hfov(name):
    return 2 * math.degrees(math.atan(CX / CAL[name]['f']))
