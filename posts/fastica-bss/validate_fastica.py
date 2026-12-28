"""fastica.py 검증. 글 렌더링과 별개로 로컬에서 실행한다.

    python3 posts/fastica-bss/validate_fastica.py

scikit-learn이 없으면 교차 확인은 건너뛴다(requirements.txt에는 넣지 않았다).
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from fastica import center, whiten, separate  # noqa: E402
from metrics import amari_index, evaluate  # noqa: E402
from signals import make_sources, mixing_db, mixing_random  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"[{'통과' if cond else '실패'}] {name} {detail}")


# 1. 중앙화와 백색화
names, S = make_sources(4, seconds=10, seed=1)
A = mixing_random(4, np.random.default_rng(1))
X = A @ S + 3.0                                   # 평균이 0이 아닌 입력
Xc, _ = center(X)
Z, K = whiten(Xc)
check("중앙화: 채널 평균이 0", np.abs(Xc.mean(1)).max() < 1e-10)
err = np.abs(np.cov(Z) - np.eye(4)).max()
check("백색화: 공분산이 단위행렬", err < 1e-10, f"(최대 오차 {err:.1e})")

# 2. W가 직교 행렬이고 같은 시드면 결과가 같다
S_est, Wt, hist = separate(X, seed=0)
W = Wt @ np.linalg.inv(K)
err = np.abs(W @ W.T - np.eye(4)).max()
check("W의 행이 정규직교", err < 1e-8, f"(최대 오차 {err:.1e})")
S_est2, _, _ = separate(X, seed=0)
check("같은 시드는 같은 결과", np.array_equal(S_est, S_est2))
check("모든 성분 수렴", all(len(h) < 200 for h in hist),
      f"(반복 횟수 {[len(h) for h in hist]})")

# 3. 잡음 없는 혼합에서 소스 복원 (2채널과 4채널, 졸업논문식 혼합과 무작위 혼합)
for n in (2, 4):
    for mix in (mixing_db, mixing_random):
        res = []
        for seed in range(10):
            _, S = make_sources(n, seconds=20, seed=seed)
            A = mix(n, np.random.default_rng(seed))
            X = A @ S
            S_est, Wt, _ = separate(X, seed=seed)
            res.append(evaluate(S, S_est, X, Wt, A))
        am = np.median([r["amari"] for r in res])
        worst = min(r["si_sdr"].min() for r in res)
        check(f"{n}채널 {mix.__name__}: 중앙 Amari < 0.05, 최악 SI-SDR > 20 dB",
              am < 0.05 and worst > 20,
              f"(Amari 중앙값 {am:.4f}, 최악 SI-SDR {worst:.1f} dB)")

# 4. scikit-learn FastICA와 교차 확인 (deflation, logcosh = tanh 비선형 함수)
try:
    from sklearn.decomposition import FastICA
except ImportError:
    print("[건너뜀] scikit-learn이 없어 교차 확인을 하지 않았다.")
else:
    for n in (2, 4):
        diffs = []
        for seed in range(5):
            _, S = make_sources(n, seconds=20, seed=seed)
            A = mixing_random(n, np.random.default_rng(seed))
            X = A @ S
            ours = amari_index(separate(X, seed=seed)[1] @ A)
            sk = FastICA(n_components=n, algorithm="deflation", fun="logcosh",
                         whiten="arbitrary-variance", max_iter=500, tol=1e-6,
                         random_state=seed)
            sk.fit(X.T)
            theirs = amari_index(sk.components_ @ A)
            diffs.append((ours, theirs))
        d = np.array(diffs)
        check(f"{n}채널: scikit-learn과 같은 수준의 분리",
              (d[:, 0] < 0.05).all() and (d[:, 1] < 0.05).all(),
              f"(Amari 직접 구현 {d[:, 0].round(4)}, scikit-learn {d[:, 1].round(4)})")

# 5. 가정이 깨지면 실패해야 한다: 두 소스가 모두 가우스
rng = np.random.default_rng(0)
Sg = rng.standard_normal((2, 100000))
A = mixing_random(2, rng)
am = [amari_index(separate(A @ Sg, seed=s)[1] @ A) for s in range(10)]
check("가우스 소스는 분리되지 않음 (Amari 중앙값 > 0.05)", np.median(am) > 0.05,
      f"(중앙값 {np.median(am):.3f})")

print("\n전체:", "통과" if ok else "실패")
sys.exit(0 if ok else 1)
