"""합성 음원 소스와 혼합 행렬. 외부 데이터 파일이 필요 없다.

실제 악기나 사람 목소리를 흉내 낸 신호가 아니라, 통계적 성질(희소한 버스트,
긴 지속음, 감쇠 음)이 서로 다른 신호를 만드는 것이 목적이다.
"""
import numpy as np

FS = 16000  # 샘플링 주파수 [Hz]


def _time(seconds, fs=FS):
    return np.arange(int(seconds * fs)) / fs


def _harmonics(f0, t, n_harm, decay):
    """기본 진동수 f0(스칼라 또는 배열)에 배음 n_harm개를 쌓는다."""
    phase = 2 * np.pi * np.cumsum(np.broadcast_to(f0, t.shape)) / FS
    return sum(np.sin(k * phase) / k ** decay for k in range(1, n_harm + 1))


def struck(seconds, rng):
    """피아노 비슷한 소리: 음이 갑자기 시작해 지수적으로 줄어든다."""
    t = _time(seconds)
    x = np.zeros_like(t)
    onsets = np.arange(0.2, seconds - 0.5, 0.9)
    for on in onsets:
        f0 = 220 * 2 ** (rng.choice([0, 2, 4, 7, 9, 12]) / 12)
        m = t >= on
        tt = t[m] - on
        x[m] += np.exp(-3.0 * tt) * _harmonics(f0, tt, 6, 1.2)
    return x


def pluck(seconds, rng):
    """기타 비슷한 소리: 더 빠르게 줄고 고음 배음이 먼저 사라진다."""
    t = _time(seconds)
    x = np.zeros_like(t)
    for on in np.arange(0.1, seconds - 0.3, 0.45):
        f0 = 110 * 2 ** (rng.choice([0, 3, 5, 7, 10]) / 12)
        m = t >= on
        tt = t[m] - on
        for k in range(1, 9):
            x[m] += np.exp(-(4.0 + 3.0 * k) * tt) * np.sin(2 * np.pi * k * f0 * tt) / k
    return x


def bowed(seconds, rng):
    """바이올린 비슷한 소리: 비브라토가 있는 톱니파가 길게 이어진다."""
    t = _time(seconds)
    f0 = 440 * 2 ** (np.cumsum(rng.standard_normal(len(t)) * 1e-4) + 0.0)
    f0 = np.clip(f0, 300, 700) * (1 + 0.01 * np.sin(2 * np.pi * 5.5 * t))
    env = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t + rng.uniform(0, 6.28)) ** 2
    return env * _harmonics(f0, t, 10, 1.0)


def voice(seconds, rng, f0_mean):
    """목소리 비슷한 소리: 음절 길이의 버스트 안에서 높이가 변하는 배음 신호."""
    t = _time(seconds)
    x = np.zeros_like(t)
    pos = 0.1
    while pos < seconds - 0.3:
        dur = rng.uniform(0.15, 0.45)
        m = (t >= pos) & (t < pos + dur)
        tt = t[m] - pos
        f0 = f0_mean * (1 + 0.15 * np.sin(np.pi * tt / dur) + rng.uniform(-0.05, 0.05))
        env = np.sin(np.pi * tt / dur) ** 2
        x[m] += env * _harmonics(f0, tt, 12, 1.0)
        pos += dur + rng.uniform(0.05, 0.4)
    return x + 0.01 * rng.standard_normal(len(t))


def voice_f(seconds, rng):
    return voice(seconds, rng, 230.0)


def voice_m(seconds, rng):
    return voice(seconds, rng, 120.0)


# 졸업논문과 같은 구성: 2개(목소리 + 기타), 4개(피아노, 여성, 바이올린, 남성)
SETS = {
    2: [("voice (F)", voice_f), ("guitar-like", pluck)],
    4: [("piano-like", struck), ("voice (F)", voice_f),
        ("violin-like", bowed), ("voice (M)", voice_m)],
}


def make_sources(n, seconds=20.0, seed=0):
    """n개(2 또는 4) 소스를 만들어 (이름 목록, 배열 (n, 샘플 수))로 돌려준다.
    각 소스는 평균 0, 표준편차 1로 맞춘다."""
    rng = np.random.default_rng(seed)
    names, rows = [], []
    for name, fn in SETS[n]:
        x = fn(seconds, rng)
        x = (x - x.mean()) / x.std()
        names.append(name)
        rows.append(x)
    return names, np.vstack(rows)


def mixing_db(n, rng):
    """졸업논문의 혼합 방식. 소스를 0 dB와 무작위 감쇠 dB만큼 줄여 채널마다 합친다.

    채널 i가 소스 j를 gains[(j - i) % n] dB 줄여서 받는다. (0 dB 하나와 서로 다른
    2 dB 단위 감쇠 n-1개를 쓰며, 감쇠 dB 범위는 [2, 5n)이다.)
    """
    atten = np.sort(rng.choice(np.arange(2, 5 * n, 2), size=n - 1, replace=False))
    gains_db = np.concatenate([[0], atten])
    A = np.array([[10 ** (-gains_db[(j - i) % n] / 20) for j in range(n)]
                  for i in range(n)])
    return A


def mixing_random(n, rng):
    """정규분포에서 뽑은 무작위 혼합 행렬 (조건수가 너무 나쁘면 다시 뽑는다)."""
    while True:
        A = rng.standard_normal((n, n))
        if np.linalg.cond(A) < 30:
            return A
