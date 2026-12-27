# -*- coding: utf-8 -*-
"""사관학교 강의·시험 그림 전수 추출 — 원본 디스크만 읽는다(스테이트 불필요, 원본 고치지 않음).

묶음 = [배치표 44×21칸 ×4바이트][색 256개 RGB555][8bpp 8×8 타일]
  배치표 값 = 뒤집기(위 2비트: 세로·가로) | 타일 위치/32,  타일 길이 = 최대값*32+64 → 다음 묶음이 바로 이어짐
  /KOUGI  : 0 부터 26묶음이 빈틈없이 이어짐      /SCHOOL : 졸업시험 2묶음 (0x6CB04, 0x73CEC)
사용: python tools/lec_extract.py  → 추출/사관학교/
"""
import glob, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isoread as R

W, H = 44, 21
PN, HEAD = W * H * 4, W * H * 4 + 512
ISO = 'D:/hospi/My Documents/한글패치/SS/ss/*Sennen Teikoku*/*(Track 01).bin'
PANEL = (200, 196, 188)      # 0번(투명) 점 자리에 까는 밝은 판 색 — 읽기용


def files():
    f = open(glob.glob(ISO)[0], 'rb')
    v = R.read_sector(f, 16)
    L = R.walk(f, int.from_bytes(v[158:162], 'little'), int.from_bytes(v[166:170], 'little'))
    return f, [e for e in L if not e['dir']]


def size(b, p):
    """묶음이면 전체 길이, 아니면 0"""
    if p + HEAD + 64 > len(b):
        return 0
    w = np.frombuffer(b[p:p + PN], '>u4')
    if (w & 0x3FFF8001).any():
        return 0
    n = HEAD + int((w & 0x7FFF).max()) * 32 + 64
    return n if p + n <= len(b) else 0


def draw(b, p):
    """→ RGBA (168×352)"""
    c = np.frombuffer(b[p + PN:p + HEAD], '>u2').astype(int)
    P = np.stack([(c >> s & 31) * 255 // 31 for s in (0, 5, 10)], 1).astype('u1')
    I = np.zeros((H * 8, W * 8), 'u1')
    for k, w in enumerate(np.frombuffer(b[p:p + PN], '>u4').tolist()):
        a = p + HEAD + (w & 0x7FFF) * 32
        t = np.frombuffer(b[a:a + 64], 'u1').reshape(8, 8)
        if w >> 31: t = t[::-1]
        if w >> 30 & 1: t = t[:, ::-1]
        I[k // W * 8:k // W * 8 + 8, k % W * 8:k % W * 8 + 8] = t
    return np.dstack([P[I], np.where(I, 255, 0).astype('u1')])


def flat(a, bg=PANEL):
    m = a[..., 3:] > 0
    return np.where(m, a[..., :3], np.array(bg, 'u1')).astype('u1')


def chain(b, p=0):
    while n := size(b, p):
        yield p, n
        p += n


NAMES = '''강의 육공 듀얼맵의 개념|강의 커서에 대하여|강의 육상 유닛의 이동|강의 유닛의 변형과 이동|강의 공군 유닛의 이동 1|강의 공군 유닛의 이동 2|강의 공격에 대하여 1|강의 공격에 대하여 2|강의 간접공격|강의 플레이어 턴의 종료|강의 COM턴 사고 화면|시험 초급 실기시험|강의 장군 유닛과 일반 유닛|강의 부대종합력 FPW|강의 FPW 회복 방법|강의 항공기의 FPW 회복|강의 기수 보충|강의 장군의 보충과 물자 SUP|강의 거점 점령|시험 중급 실기시험|강의 색적의 개념 1|강의 색적의 개념 2|강의 색적의 개념 3|강의 색적의 개념 4|강의 날씨 변화가 전투에 주는 영향|시험 상급 실기시험|시험 졸업시험 40점|시험 졸업시험 100점'''.split('|')


def tiles(b, o, idx, w):
    I = np.zeros((len(idx) // w * 8, w * 8), int)
    for i, x in enumerate(idx):
        I[i // w * 8:i // w * 8 + 8, i % w * 8:i % w * 8 + 8] = np.frombuffer(b[o + x * 64:o + x * 64 + 64], 'u1').reshape(8, 8)
    return I


def main():
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '미리보기', '사관학교_원본')
    D = {k: os.path.join(out, k) for k in ('1_화면합성_4배', '2_투명배경_원본크기', '3_제목과_배경')}
    for d in D.values(): os.makedirs(d, exist_ok=True)
    f, E = files()
    k, s = [next(R.read_range(f, e['lba'], e['size']) for e in E if e['path'] == n) for n in ('/KOUGI', '/SCHOOL')]
    # /SCHOOL 색: 0x42E4 에 0x500색 (0x200 배경, 0x300 판, 0x400 제목)
    c = np.frombuffer(s[0x42E4:0x4CE4], '>u2').astype(int)
    P = np.stack([(c >> q & 31) * 255 // 31 for q in (0, 5, 10)], 1).astype('u1')
    save = lambda a, d, n, z=1: Image.fromarray(a).resize((a.shape[1] * z, a.shape[0] * z), 0).save(os.path.join(D[d], n))
    pan = tiles(s, 0x51A34, [x // 2 for x in np.frombuffer(s[0x506F4:0x51A34], '>u2').tolist()], 44)
    pg = P[0x300 + pan]
    board = pg[224:224 + H * 8]
    save(np.dstack([pg[:224], np.where(pan[:224], 255, 0).astype('u1')]), '3_제목과_배경', '제목판.png')
    save(board, '3_제목과_배경', '강의판.png')
    save(P[0x200 + tiles(s, 0x3D2F4, [(x & 0x7FFF) // 2 - 0x1000 for x in np.frombuffer(s[0x3BFB4:0x3D2F4], '>u4').tolist()], 44)], '3_제목과_배경', '사관학교_배경.png')
    m = [((x & 0x7FFF) - 0x2A00) // 2 for x in np.frombuffer(s[0x66A14:0x678C4], '>u4').tolist()]
    for nm, z in (('제목_초급·중급·상급전투강의·졸업시험', tiles(s, 0x678C4, m[:400], 20)), ('부제', tiles(s, 0x678C4, m[400:], 36))):
        save(np.dstack([P[0x400 + z], np.where(z, 255, 0).astype('u1')]), '3_제목과_배경', nm + '.png')
    A = [draw(k, p) for p, _ in chain(k)] + [draw(s, p) for p, _ in chain(s, 0x6CB04)]
    assert len(A) == len(NAMES) == 28
    S = [np.where(a[..., 3:] > 0, a[..., :3], board).astype('u1') for a in A]
    for i, (a, b, n) in enumerate(zip(A, S, NAMES), 1):
        save(b, '1_화면합성_4배', '%02d_%s.png' % (i, n), 4)
        save(a, '2_투명배경_원본크기', '%02d_%s.png' % (i, n))
    g = 6
    sh = Image.new('RGB', (4 * (704 + g) + g, 7 * (336 + g) + g), (30, 30, 30))
    for i, b in enumerate(S):
        sh.paste(Image.fromarray(b).resize((704, 336), 0), (g + i % 4 * (704 + g), g + i // 4 * (336 + g)))
    sh.save(os.path.join(out, '00_전체_한눈에.png'))
    print('저장', len(A), '장 →', out)
    return A, S


if __name__ == '__main__':
    main()
