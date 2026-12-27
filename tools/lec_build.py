# -*- coding: utf-8 -*-
"""사관학교 강의·시험 그림 28장 한글판 만들기 — 원본 디스크 바이트에서 매번 새로 (work/lec28/KOUGI·SCHOOL 사본).
배치표가 묶음 안에 있어 타일을 새로 깔 수 있다: 같은 타일 합치기 → 원본 타일 수 이하 확인 → 묶음 길이 그대로.
사용: python tools/lec_build.py [번호…]   → work/lec28/out/{KOUGI,SCHOOL}, 미리보기/사관학교_한글/
"""
import os, re, sys, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, r'C:\claude\utils\font\han7']
import lec_extract as X, han7
from lec_kr import SPEC
W28 = os.path.join(ROOT, 'work', 'lec28'); OUT = os.path.join(ROOT, '미리보기', '사관학교_한글')
FONT = 'C:/Windows/Fonts/NotoSansKR-VF.ttf'
INK = np.array([33, 24, 33.])
_f = {}; RNG = np.random.default_rng(7)


def font(px, w):
    if (px, w) not in _f:
        f = ImageFont.truetype(FONT, px); f.set_variation_by_axes([w]); _f[px, w] = f, f.getbbox('가')[1]
    return _f[px, w]


def textmask(t, px, w, s):
    """→ 덮임 0~1 (글자 윗줄이 0행+2)"""
    if s:
        a = np.zeros((12, 8 * len(t) + 2)); x = 0
        for ch in t:
            if ch.isdigit():
                D = {'0': '757', '1': '', '2': '', '4': '', '5': ''}
                g = {'1': '010 110 010 010 010 010 111', '2': '111 001 001 111 100 100 111', '4': '101 101 101 111 001 001 001', '5': '111 100 100 111 001 001 111'}[ch].split()
                for r, l in enumerate(g):
                    for c, v in enumerate(l): a[2 + r, x + c] = v == '1'
                x += 5
            else:
                a[2:10, x:x + 8] = np.array(han7.glyph(ch, rows=s.__class__(7) if s == 7 else 8))[:8, :8]; x += 8
        return a[:, :x]
    f, top = font(px, w)
    if len(t) > 1 and ('「' in t or '」' in t):     # 낫표의 빈 반쪽을 줄여 붙인다
        out = np.zeros((px + 9, 4 + int(f.getlength(t)) + 4)); x = 0; h = px // 2 - 1
        for q in re.split('([「」])', t):
            if not q: continue
            m = textmask(q, px, w, 0); a = m.shape[1] - 4
            if q == '「': m = m.copy(); m = m[:, h:]; a -= h
            if q == '」': a -= h
            e = min(m.shape[1], out.shape[1] - x); out[:, x:x + e] = np.maximum(out[:, x:x + e], m[:, :e]); x += a
        return out[:, :x + 4]
    n = int(round(f.getlength(t))) + 4
    im = Image.new('L', (n, px + 9)); ImageDraw.Draw(im).text((1, 2 - top), t, 255, font=f)
    return np.asarray(im) / 255.


def dil(m, n=1):
    for _ in range(n):
        q = m.copy(); q[1:] |= m[:-1]; q[:-1] |= m[1:]; q[:, 1:] |= m[:, :-1]; q[:, :-1] |= m[:, 1:]; m = q
    return m


def near(I, bad, good, par=2):
    """bad 점을 같은 무늬 자리(par)의 가장 가까운 good 점으로"""
    gy, gx = np.nonzero(good); out = I.copy()
    for y, x in zip(*np.nonzero(bad)):
        k = ((gy - y) % par == 0) & ((gx - x) % par == 0)
        if not k.any(): k = slice(None)
        yy, xx = gy[k], gx[k]; d = (yy - y) ** 2 * 1.01 + (xx - x) ** 2; j = np.argmin(d) if par != 2 or len(d) < 8 else RNG.choice(np.argsort(d)[:6]); out[y, x] = I[yy[j], xx[j]]
    return out


def make(n, Is, Ps, board):
    sp = SPEC[n]; I = Is[n - 1].astype(int).copy(); P = Ps[n - 1].astype(int); warn = []
    rgb = lambda i: np.stack([(P[i] >> s & 31) * 255 / 31 for s in (0, 5, 10)], -1)
    R = rgb(I); R0 = R.copy(); T0 = I == 0
    near_i = lambda c, use: int(use[np.argmin(((rgb(use) - c) ** 2).sum(1))])
    used0 = np.unique(I[I > 0])
    shifts = []
    for x0, y0, x1, y1, d in sp['mv']:
        q = R[y0:y1, x0:x1].sum(2)
        shifts.append((x0 + d, y0, (q > 560) if q.max() > 600 and n == 8 else (q < 150), I[y0:y1, x0:x1].copy()))
        sp['er'].append(('h' if n == 8 else 'm', x0, y0, x1, y1))
    def icon(j):
        q = Is[j - 1].astype(int); c = np.stack([(Ps[j - 1].astype(int)[q] >> z & 31) * 255 / 31 for z in (0, 5, 10)], -1)
        return (c[..., 0] - c[..., 1] > 48) | (c[..., 2] - c[..., 0] > 30)
    def strokes(j):
        q = Is[j - 1].astype(int); c = np.stack([(Ps[j - 1].astype(int)[q] >> z & 31) * 255 / 31 for z in (0, 5, 10)], -1); m = np.zeros(q.shape, bool)
        for e in SPEC[j]['er']:
            if e[0] == 'M': m[e[2]:e[4], e[1]:e[3]] = 1
        w = m & (c.min(2) > 118) & (c[..., 2] > c[..., 1] - 12); w = dil(w); w = w | np.roll(np.roll(w, 1, 0), 1, 1) | np.roll(w, 1, 0) | np.roll(w, 1, 1); return w | (dil(w) & (c.sum(2) < 60))
    guard = np.zeros(I.shape, bool)       # 지운 뒤 글을 얹어도 되는 자리
    for k, x0, y0, x1, y1 in sp['er']:
        s = np.s_[y0:y1, x0:x1]; r = R0[s]; lum = r.sum(2) / 3
        if k == 'b':
            I[s] = 0; guard[s] = 1; continue
        if k == 'M':
            don = [j for j in (12, 20, 26, 27, 28) if j != n]; ic = {j: dil(icon(j), 1) for j in don}; own = dil(icon(n)); tm = {j: strokes(j) for j in don}; left = np.zeros(I.shape, bool)
            for y in range(y0, y1):
                for x in range(x0, x1):
                    c = [np.stack([(int(Ps[j - 1][Is[j - 1][y, x]]) >> q & 31) * 255 / 31 for q in (0, 5, 10)]) for j in don
                         if not ic[j][y, x] and not tm[j][y, x]]
                    if own[y, x]: continue
                    if not c: left[y, x] = 1; continue
                    c = np.array(c); m = c[np.argmin(np.abs(c[:, None] - c[None]).sum((1, 2)))] if len(c) > 2 else c[0]
                    if np.abs(R0[y, x] - m).max() > 26: I[y, x] = near_i(m, used0)
            q = rgb(I).sum(2); ring = np.median([np.roll(np.roll(q, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b], 0); z9 = np.zeros(I.shape, bool); z9[s] = 1; left |= z9 & (q < 60) & (ring > 170) & ~own
            if left.any():
                a = np.s_[y0 - 6:y1 + 6, x0 - 6:x1 + 6]; g = np.zeros(I.shape, bool); g[a] = ~dil(left | own)[a] & (rgb(I).min(2) < 150)[a]; I = near(I, dil(left), g, 1)
            guard[s] = 1; continue
        # 칸 둘레까지 넉넉히 보고 깨끗한 점을 고른다
        g = np.zeros(I.shape, bool)
        if k == 'p':
            lum0 = R0[s].reshape(-1, 3); v, c = np.unique((lum0 // 6).astype(int), axis=0, return_counts=True); md = v[c.argmax()] * 6 + 3
            ok = np.abs(R0 - md).max(2) < 17
            if not (ok[s] & ~dil(~ok)[s]).any() or n == 25: s2 = np.s_[y0 - 6:y1 + 6, x0 - 8:x1 + 8]; g[s2] = ok[s2] & ~dil(~ok)[s2]
            bad = np.zeros(I.shape, bool); bad[s] = dil(~ok)[s]; g[s] = ok[s] & ~dil(~ok)[s]
            if n not in (14, 25): 
                c = np.bincount(I[g]).argmax(); I[s] = c; e = np.zeros_like(g); e[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = 1
                same = I == c; nb = sum(np.roll(np.roll(same, a, 0), b, 1).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1)) - same
                I[e & (I > 0) & (np.abs(R0 - md).max(2) < 22) & (nb >= 6)] = c
            else: I = near(I, bad, g, 4)
        elif k == 'm' and n == 11:
            # 판 안쪽(27~129, 43~54)의 글자 없는 아래 네 줄(51~54)을 옆으로 밀어 가며 위로 깐다
            for y in range(43, 51): I[y, 27:130] = np.roll(I[51 + (y - 43) % 4, 27:130], 37 * ((y - 43) // 4 + 1))
        elif k == 'k':
            L = R0.sum(2) / 3; t = L < 48; hi = 48
            if y1 - y0 >= 5:
                hi = 90
                for y in range(y0, y1):
                    if (L[y, x0:x1] < 92).mean() > .85:
                        q = I[y, x0:x1][L[y, x0:x1] >= 48]
                        if len(q): I[y, x0:x1] = np.where(L[y, x0:x1] < 48, np.bincount(q).argmax(), I[y, x0:x1])
                    else: t[y, x0:x1] = L[y, x0:x1] < hi
            bad = np.zeros_like(g); bad[s] = t[s]
            a = np.s_[y0:y1, x0 - 4:x1 + 6]; g[a] = ~dil(t)[a] & (R0.sum(2) / 3 > (52 if y1 - y0 < 5 else 108))[a]; I = near(I, bad, g, 2)
        elif k == 'q':
            L = R0.sum(2) / 3; md = np.percentile(L[s], 80); mc = np.median(R0[s][L[s] > md - 8], 0); t = np.abs(R0 - mc).max(2) > 20
            bad = np.zeros_like(g); bad[s] = dil(t)[s]; a = np.s_[y0 - 5:y1 + 5, x0 - 6:x1 + 6]; g[a] = ~dil(t)[a]
            I = near(I, bad, g, 2)
        elif k == 'm':
            t = R0.sum(2) / 3 < 104; bad = np.zeros_like(g); bad[s] = dil(t)[s]
            a = np.s_[max(0, y0 - 1):y1 + 1, max(0, x0 - 3):x1 + 6]; g[a] = ~dil(t, 2)[a] & (R0.sum(2) / 3 < 185)[a]; g[:y0] = 0; g[y1:] = 0
            if g.sum() < 40: g[a] = ~dil(t)[a] & (R0.sum(2) / 3 < 185)[a]
            for q in sp['er']:
                if q[0] == 'm' and q[1:] != (x0, y0, x1, y1): g[q[2]:q[4], q[1]:q[3]] = 0
            I = near(I, bad, g, 2)
        elif k == 'h':
            bad = np.zeros_like(g); L = R0.sum(2) / 3
            for y in range(y0, y1):
                row = I[y, 184:252]; lr = L[y, 184:252]; lo = np.median(lr[lr <= np.percentile(lr, 45)])
                c = np.bincount(row[np.abs(lr - lo) < 12]).argmax(); bad[y, x0:x1] = L[y, x0:x1] > lo + 14; I[y, x0:x1] = np.where(bad[y, x0:x1], c, I[y, x0:x1])
        elif k == 'r':
            t = R0[..., 0] - R0[..., 1] > 28; bad = np.zeros_like(g); bad[s] = dil(t)[s]
            t = (R0[..., 0] - R0[..., 1] > 10); t = dil(t); val = {}
            for y in range(y0, y1):
                c = R0[y, x0:x1][~t[y, x0:x1]]
                if len(c) >= 3: val[y] = np.median(c, 0)
            ys = sorted(val)
            for y in range(y0, y1):
                v = np.array([np.interp(y, ys, [val[q][z] for q in ys]) for z in range(3)]); b2 = (np.arange(X.W * 8) >= x0) & (np.arange(X.W * 8) < x1); I[y, b2] = near_i(v, used0)
        elif k == 'l':
            L = R0.sum(2) / 3; mn = np.min([np.roll(np.roll(L, a, 0), b, 1) for a in range(-3, 4) for b in range(-3, 4)], 0)
            t = (L > mn + 26) & (L > 52); bad = np.zeros_like(g); bad[s] = dil(t)[s]
            a = np.s_[y0 - 2:y1 + 2, x0 - 3:x1 + 3]; g[a] = ~dil(t)[a]
            if 'disc' not in sp:
                yy, xx = np.mgrid[62:112, 118:178]; red = (R0[..., 0] - R0[..., 1] > 18)[62:112, 118:178]; cl = ~dil(L > 60)[62:112, 118:178]; best = (-1,)
                for cy in np.arange(78, 112, 1.):
                    for cx in np.arange(95, 130, 1.):
                        r2 = (yy - cy) ** 2 + (xx - cx) ** 2
                        for r in np.arange(28, 52, 1.): best = max(best, (((r2 > r * r) == red)[cl].mean(), cy, cx, r))
                Y, Z = np.mgrid[:R0.shape[0], :R0.shape[1]]; sp['disc'] = (Y - best[1]) ** 2 + (Z - best[2]) ** 2 <= best[3] ** 2; print('원', best)
            D0 = sp['disc']; o = np.zeros_like(g); o[s] = ~D0[s]; o &= (np.arange(R0.shape[1]) > 118)
            cr = np.bincount(I[o & ~dil(t, 2)]).argmax() if (o & ~dil(t, 2)).any() else near_i(np.array([33, 0, 0.]), used0)
            I[o & (R0[..., 0] < 250)] = cr; bad &= ~o; g &= D0 | (np.arange(R0.shape[1]) <= 118); gy, gx = np.nonzero(g); cg = R0[gy, gx]
            for y, x in zip(*np.nonzero(bad)):
                d = (gy - y) ** 2 + (gx - x) ** 2; j = np.argsort(d)[:8]; w = 1 / d[j]; u, iv = np.unique((cg[j] // 14).astype(int), axis=0, return_inverse=True); iv = iv.ravel(); b3 = np.bincount(iv, w).argmax(); I[y, x] = I[gy[j][iv == b3][0], gx[j][iv == b3][0]]
        guard[s] = 1
    if n == 25:
        I[109:131, 225:281] = I[85:107, 225:281]; I[133:155, 225:281] = I[85:107, 225:281]
    for x0, y0, x1, y1 in sp['ln']:
        li = near_i(np.array([189, 189, 200]), used0); m = max(abs(x1 - x0), abs(y1 - y0))
        for q in range(m + 1):
            y, x = round(y0 + (y1 - y0) * q / m), round(x0 + (x1 - x0) * q / m)
            if I[y, x] == 0: I[y, x] = li
    for x, y, m, src in shifts:
        a = I[y:y + m.shape[0], x:x + m.shape[1]]; a[m] = src[m]
    plate = I.copy()
    # ── 글 ──
    under = np.where((I == 0)[..., None], board, rgb(I)); want = under.copy(); cov = np.zeros(I.shape)
    for x, y, t, o in sp['tx']:
        px, w, s = o.get('px', 12), o.get('w', 600), o.get('s'); seg = t if isinstance(t, list) else [(t, None)]
        ms = [(textmask(q, px, w, s), c or o.get('c', INK)) for q, c in seg]
        adv = [m.shape[1] - (0 if s else 4) for (q, _), (m, _) in zip(seg, ms)]
        tot = sum(adv); X0 = int(round(x - (tot / 2 if o.get('a') == 'c' else tot if o.get('a') == 'r' else 0))); X1 = X0 + tot
        for (m, c), a in zip(ms, adv):
            for dx, dy, cc in (((1, 1, np.array([16, 16, 8.])), (0, 1, np.array([16, 16, 8.])), (1, 0, np.array([16, 16, 8.]))) if o.get('sh') else ()) + ((0, 0, np.array(c, float)),):
                for yy, xx in zip(*np.nonzero(m > .1)):
                    Y, XX = y - 2 + yy + dy, X0 - (0 if s else 1) + xx + dx
                    if not guard[Y, XX] and m[yy, xx] > .3: warn.append((str(t)[:14], XX, Y))
                    v = m[yy, xx]; want[Y, XX] = want[Y, XX] * (1 - v) + cc * v; cov[Y, XX] = max(cov[Y, XX], v)
            X0 += a
    # 제목 밑줄: 한글 제목 길이에 맞춘다(원본처럼 양옆 3픽셀)
    if n not in (12, 20, 26, 27, 28):
        tx = np.nonzero((cov[8:28] > .3).any(0))[0]; a, b = tx.min() - 3, tx.max() + 4; got = []
        d = (I[30] > 0) & (R0[30].sum(1) / 3 < 110); xs = np.nonzero(d)[0]; r = max(np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1), key=len); u, v = int(r[0]), int(r[-1]) + 1
        for y in (29, 30, 31, 32):                          # 본줄 30 + 위아래 옅은 그림자 줄까지 함께
            k = np.arange(u - 2, v + 2); k = k[(I[y, k] > 0)]
            if len(k) < (v - u) * .6: 
                if y != 30 and len(k): got.append((y, '일부', len(k)))
                continue
            c = np.bincount(I[y, k]).argmax(); I[y, k] = 0; I[y, a:b] = c; got.append((y, int(k[0]), int(k[-1]) + 1))
            under[y] = np.where((I[y] == 0)[:, None], board[y], rgb(I)[y]); want[y] = np.where((cov[y] > 0)[:, None], want[y], under[y]); plate[y] = I[y]
        print('밑줄', n, got, '→', a, b)
    ink = cov > .1
    # ── 색: 원래 색표에서 고르되, 일본어를 지워 빈 번호는 새 중간색에 쓴다 ──
    P2 = P.copy(); keep = np.unique(I[(I > 0) & ~ink]); free = [i for i in range(1, 255) if i not in set(keep.tolist())]
    q5 = np.clip(np.round(want[ink] * 31 / 255), 0, 31).astype(int); u, inv, cnt = np.unique(q5, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    use = [i for i in keep]; col5 = lambda i: np.array([P2[i] & 31, P2[i] >> 5 & 31, P2[i] >> 10 & 31])
    err = np.min([((u - col5(i)) ** 2).sum(1) for i in use], 0); nf = len(free)
    while free and (err * cnt).max() > 0:
        j = (err * np.sqrt(cnt)).argmax(); i = free.pop(0); P2[i] = u[j][0] | u[j][1] << 5 | u[j][2] << 10; use.append(i); err = np.minimum(err, ((u - u[j]) ** 2).sum(1))
    cols = np.array([col5(i) for i in use]); best = np.array(use)[((u[:, None] - cols[None]) ** 2).sum(2).argmin(1)]
    I[ink] = best[inv]
    return I, P2, plate, P, dict(warn=warn, free=nf, err=float(np.sqrt(err.max()) * 8))


def pack(I, P, ntile):
    """→ 묶음 바이트, 쓴 타일 수 (좌우·상하 뒤집은 같은 타일도 합침)"""
    D = {}; pn = []; T = []
    for k in range(X.W * X.H):
        t = I[k // X.W * 8:k // X.W * 8 + 8, k % X.W * 8:k % X.W * 8 + 8].astype('u1')
        b = t.tobytes()
        if b not in D:
            j = len(T); T.append(b)
            for f, v in ((0, t), (0x40000000, t[:, ::-1]), (0x80000000, t[::-1]), (0xC0000000, t[::-1, ::-1])): D.setdefault(v.tobytes(), f | j * 2)
        pn.append(D[b])
    n = len(T); T += [bytes(64)] * (ntile - n)
    return np.array(pn, '>u4').tobytes() + P.astype('>u2').tobytes() + b''.join(T), n


def titles(s):
    """/SCHOOL 제목 4종(20칸×4줄×5)·부제(36칸×3줄×5) — 배치표 0x66A14, 타일 0x678C4(329개)"""
    MT, TL, N = 0x66A14, 0x678C4, 329
    pal = np.frombuffer(bytes(s[0x42E4:0x4CE4]), '>u2').astype(int)[0x400:]
    P = np.stack([(pal >> q & 31) * 255 / 31 for q in (0, 5, 10)], 1)
    raw = np.frombuffer(bytes(s[MT:TL]), '>u4').copy(); m = [((x & 0x7FFF) - 0x2A00) // 2 for x in raw.tolist()]
    A = [X.tiles(bytes(s), TL, m[:400], 20), X.tiles(bytes(s), TL, m[400:], 36)]
    use = np.unique(np.concatenate([a.ravel() for a in A])); use = use[use > 0]; lum = lambda a: np.where(a > 0, P[a].sum(2) / 3, 255)
    old = [a.copy() for a in A]; bg = np.array([152, 146, 130.])
    out = []
    for z, (a, rh) in enumerate(((A[0], 32), (A[1], 24))):
        d = lum(a) < (95 if z == 0 else 118); n = np.zeros_like(a)
        for r in range(5):                                  # 밑줄(가로로 길게 이어진 어두운 줄)만 남긴다
            for y in range(r * rh, r * rh + rh):
                run = d[y].sum()
                if run > (140 if z == 0 else 80) and np.diff(np.nonzero(d[y])[0]).max() == 1: n[y] = np.where(d[y], a[y], 0)
        W = n.shape[1]; cov = np.zeros(n.shape)
        if z == 0:
            for r, t in enumerate(('초급전투강의', '중급전투강의', '상급전투강의', '졸업시험', '졸업시험')):
                for i, ch in enumerate(t):
                    g = textmask(ch, 22, 700, 0); cx = 80 + (i - (len(t) - 1) / 2) * 25.5; ys, xs = np.nonzero(g > .1)
                    x = int(round(cx - (xs.min() + xs.max() + 1) / 2)); y = r * 32 + 11 - int(round((np.nonzero(textmask('급', 22, 700, 0) > .1)[0].min() + np.nonzero(textmask('급', 22, 700, 0) > .1)[0].max()) / 2))
                    for yy, xx in zip(ys, xs): cov[max(y + yy, 0), x + xx] = max(cov[max(y + yy, 0), x + xx], g[yy, xx])
        else:
            for r, t in enumerate(('병기의 이동과 전투에 대하여', '「병기 보충」과「도시 점령」에 대하여', '「색적효과」와「날씨」에 대하여', '최종 능력 심사', '최종 능력 심사')):
                g = textmask(t, 15, 600, 0); xs = np.nonzero(g > .1)[1]; x = int(round(144 - (xs.min() + xs.max() + 1) / 2)) + (4 if r == 0 else 0)
                for yy, xx in zip(*np.nonzero(g > .1)): cov[r * 24 + yy - 1, x + xx] = g[yy, xx]
        ink = cov > .12; c = bg * (1 - cov[ink][:, None]) + INK * cov[ink][:, None]
        n[ink] = use[((c[:, None] - P[use][None]) ** 2).sum(2).argmin(1)]; out.append(n)
    D = {}; T = []; k = 0
    for a, w in zip(out, (20, 36)):
        for i in range(a.size // 64):
            t = a[i // w * 8:i // w * 8 + 8, i % w * 8:i % w * 8 + 8].astype('u1').tobytes()
            if t not in D: D[t] = len(T); T.append(t)
            raw[k] = (int(raw[k]) & 0xFFFF8000) | (0x2A00 + D[t] * 2); k += 1
    assert len(T) <= N, len(T)
    s[MT:TL] = raw.tobytes(); s[TL:TL + N * 64] = b''.join(T) + bytes(64 * (N - len(T)))
    print('제목·부제 타일 %d/%d' % (len(T), N))
    bd = np.asarray(Image.open(ROOT + '/미리보기/사관학교_원본/3_제목과_배경/제목판.png').convert('RGB'))[60:220, 30:318]
    v = []
    for a, b2 in zip(old, out):
        q = []
        for e in (a, b2):
            w = bd[:e.shape[0], :e.shape[1]].copy(); w[e > 0] = P[e[e > 0]]; q.append(w)
        v.append(np.hstack([q[0], np.zeros((q[0].shape[0], 6, 3), 'u1'), q[1]]))
    W = max(e.shape[1] for e in v); v = np.vstack([np.pad(e, ((0, 6), (0, W - e.shape[1]), (0, 0))) for e in v])
    Image.fromarray(v.astype('u1')).resize((v.shape[1] * 4, v.shape[0] * 4), 0).save(OUT + '/29_제목과 부제(왼쪽 원본, 오른쪽 한글).png')


def main():
    b = {k: open(os.path.join(W28, k), 'rb').read() for k in ('KOUGI', 'SCHOOL')}
    o = {k: bytearray(v) for k, v in b.items()}
    B = [('KOUGI', p, n) for p, n in X.chain(b['KOUGI'])] + [('SCHOOL', p, n) for p, n in X.chain(b['SCHOOL'], 0x6CB04)]
    Is, Ps = np.load(W28 + '/I.npy'), np.load(W28 + '/P.npy')
    board = np.asarray(Image.open(ROOT + '/미리보기/사관학교_원본/3_제목과_배경/강의판.png').convert('RGB')).astype(float)
    pk = {}
    os.makedirs(OUT + '/4배_원본과_나란히', exist_ok=True); os.makedirs(W28 + '/out', exist_ok=True); os.makedirs(W28 + '/chk', exist_ok=True)
    only = [int(a) for a in sys.argv[1:]] or range(1, 29)
    show = lambda I, P: np.where(I[..., None] > 0, np.stack([(P[I] >> s & 31) * 255 // 31 for s in (0, 5, 10)], -1), board).astype('u1')
    for n in only:
        f, p, ln = B[n - 1]; nt = (ln - X.HEAD) // 64
        I, P2, plate, P, r = make(n, Is, Ps, board)
        if (Is[n - 1] == I).all(): print('바뀐 것 없음', n)
        d, used = pack(I, P2, nt)
        a = X.draw(d, 0); pk[n] = (d if used > nt or f == 'SCHOOL' else d[:X.HEAD + used * 64], used)
        if f == 'SCHOOL': assert len(d) == ln; o[f][p:p + ln] = d
        if 1:
            assert (np.where(a[..., 3:] > 0, a[..., :3], board).astype('u1') == show(I, P2)).all()
        im = [show(Is[n - 1].astype(int), P), show(plate, P), show(I, P2)]
        z = lambda a, k: np.repeat(np.repeat(a, k, 0), k, 1)
        Image.fromarray(np.vstack([z(im[0], 4), np.zeros((8, 1408, 3), 'u1'), z(im[2], 4)])).save('%s/4배_원본과_나란히/%02d_%s.png' % (OUT, n, X.NAMES[n - 1]))
        Image.fromarray(np.vstack([z(im[1], 4), z(im[2], 5)[:, :1408 + 352][:, :1408] if 0 else z(im[2], 4)])).save('%s/chk/%02d.png' % (W28, n))
        np.save('%s/chk/%02d.npy' % (W28, n), im[2]); np.save('%s/chk/p%02d.npy' % (W28, n), im[1]); np.save('%s/chk/z%02d.npy' % (W28, n), plate == 0)
        w = sorted(set(x[0] for x in r['warn']))
        print(n, X.NAMES[n - 1], '타일 %d/%d%s' % (used, nt, ' (자리 옮김)' if used > nt else ''), '빈 색 %d 색차 %.0f' % (r['free'], r['err']), '★자리 밖: ' + ' | '.join('%s %s' % (q, [(a, b) for t, a, b in r['warn'] if t == q][:2]) for q in w) if w else '')
    if len(pk) == 28:       # /KOUGI: 묶음을 다시 이어 깔고 끝의 게임 목록(20바이트×26)을 고친다
        end = B[25][1] + B[25][2]; tb = np.frombuffer(b['KOUGI'], '>u4', 130, end).reshape(26, 5).copy(); q = 0
        kk = bytearray(len(o['KOUGI'])); kk[end:] = b['KOUGI'][end:]
        for i in range(26):
            p0 = B[i][1]; z = 0x200000 + p0
            assert tb[i].tolist() == [z + X.PN, 0x1000000, z, z + X.HEAD, B[i][2] - X.HEAD], i
            d, u = pk[i + 1]; assert q + len(d) <= end
            if len(d) == X.HEAD + u * 64 and u > 0: pass
            kk[q:q + len(d)] = d; z = 0x200000 + q; tb[i] = [z + X.PN, 0x1000000, z, z + X.HEAD, len(d) - X.HEAD]; q += len(d)
        kk[end:end + 520] = tb.astype('>u4').tobytes(); o['KOUGI'] = kk
        print('KOUGI 다시 이음: 끝 %#x / %#x (남음 %d)' % (q, end, end - q))
        titles(o['SCHOOL'])
    for k in o: open(W28 + '/out/' + k, 'wb').write(o[k])
    if len(list(only)) == 28:
        g = 6; sh = Image.new('RGB', (4 * (704 + g) + g, 7 * (336 + g) + g), (30, 30, 30))
        for i in range(28):
            sh.paste(Image.fromarray(np.load('%s/chk/%02d.npy' % (W28, i + 1))).resize((704, 336), 0), (g + i % 4 * (704 + g), g + i // 4 * (336 + g)))
        sh.save(OUT + '/00_전체_한눈에.png')


if __name__ == '__main__':
    main()
