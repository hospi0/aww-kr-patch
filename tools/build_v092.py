# -*- coding: utf-8 -*-
"""v0.92 빌드 — 원본 트랙 1 + v0.91 xdelta(build/v092/base_v091.xdelta) 위에 사관학교 강의·시험·제목 그림을 넣는다.
먼저 `python tools/lec_build.py` 로 work/lec28/out/{KOUGI,SCHOOL} 을 만든다. 결과: build/v092/track01_v092.bin
"""
import hashlib, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import ecc
from isoread import TRACK1, RAW, HDR, USER, read_range
D = os.path.join(ROOT, 'build', 'v092'); OUT = os.path.join(D, 'track01_v092.bin'); L = os.path.join(ROOT, 'work', 'lec28')
KOUGI, SCHOOL = (1199, 986536), (951, 507172)          # lba, 크기
# 오프닝·타이틀·엔딩(work/kr, 원본과 같은 크기로 통째 교체)
KR = {'OPENING1.CPK': (168564, 21333256), 'ITITLE.DAT': (205339, 193696), **{f'END{i}.PIC': (l, 473088) for i, l in enumerate((243676, 243907, 244138, 244369, 244600, 244831, 245062))}}
PIC = (0x66A14, 0x73CF4 + 29296)                       # /SCHOOL 안의 제목·부제·졸업시험 그림 구간


def md5(p):
    with open(p, 'rb') as f: return hashlib.file_digest(f, 'md5').hexdigest().upper()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    assert md5(TRACK1) == '38B165ABBA4444CC4D8B0E922350AC33'
    subprocess.run([r'C:\claude\utils\xdelta.exe', '-d', '-f', '-B', str(1 << 29), '-s', TRACK1, os.path.join(D, 'base_v091.xdelta'), OUT], check=True)
    assert md5(OUT) == '322ED0FCDA5C1CC0189D9D042500357B'; base = open(OUT, 'rb').read()
    k = open(os.path.join(L, 'out', 'KOUGI'), 'rb').read(); s = open(os.path.join(L, 'out', 'SCHOOL'), 'rb').read(); s0 = open(os.path.join(L, 'SCHOOL'), 'rb').read()
    assert all(s[i] == s0[i] for i in range(len(s)) if not PIC[0] <= i < PIC[1])
    with open(OUT, 'r+b') as f:
        cur = bytearray(read_range(f, *SCHOOL)); cur[PIC[0]:PIC[1]] = s[PIC[0]:PIC[1]]; n = set()
        for o in (0x39B54, 0x39D96):   # «공군후보생 (이름)다。» → «(이름)。» (하스피) — 길이 그대로, 뒤는 빈칸
            assert cur[o - 2:o + 6] == bytes.fromhex('fff9003f011c0000'), hex(o); cur[o:o + 6] = bytes.fromhex('011c00000000')
        kr = [(v, open(os.path.join(ROOT, 'work', 'kr', n_), 'rb').read()) for n_, v in KR.items()]
        for (lba, size), new in ((KOUGI, k), (SCHOOL, bytes(cur)), *kr):
            assert len(new) == size
            for i in range(0, size, USER):
                q = lba + i // USER; f.seek(q * RAW); raw = bytearray(f.read(RAW)); assert bytes(ecc.fix_sector(bytes(raw))) == bytes(raw), q
                b = new[i:i + USER]
                if raw[HDR:HDR + len(b)] == b: continue
                raw[HDR:HDR + len(b)] = b; f.seek(q * RAW); f.write(ecc.fix_sector(bytes(raw))); n.add(q)
        assert read_range(f, *KOUGI) == k and read_range(f, *SCHOOL) == bytes(cur) and all(read_range(f, *v) == b for v, b in kr)
    now = open(OUT, 'rb').read(); assert len(now) == len(base)
    diff = {q for q in range(len(now) // RAW) if now[q * RAW:q * RAW + RAW] != base[q * RAW:q * RAW + RAW]}
    assert diff == n; print('바꾼 섹터', len(n), min(n), max(n), '· 그 밖 변경 0 · md5', md5(OUT))


if __name__ == '__main__':
    main()
