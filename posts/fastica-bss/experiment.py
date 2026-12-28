"""시드를 바꿔 가며 한 번의 실험을 돌리고 결과를 요약한다."""
import numpy as np

from fastica import center, separate, whiten
from metrics import amari_index, evaluate
from signals import make_sources


def run_trial(n, mix, seed, seconds=20.0):
    """소스 n개를 만들어 섞고 FastICA로 분리한 결과를 지표 사전으로 돌려준다.
    seed는 소스, 혼합 행렬, FastICA의 초기 벡터를 모두 정한다."""
    _, S = make_sources(n, seconds, seed)
    A = mix(n, np.random.default_rng(seed))
    X = A @ S
    S_est, W_total, hist = separate(X, seed=seed)
    r = evaluate(S, S_est, X, W_total, A)
    _, K = whiten(center(X)[0])
    r["amari_white_only"] = amari_index(K @ A)  # 백색화만 하고 회전을 구하지 않았을 때
    r["iters"] = [len(h) for h in hist]
    return r


def summarize(trials):
    """여러 시드의 결과를 중앙값과 사분위수로 묶는다."""
    q = lambda v: np.percentile(v, [25, 50, 75])
    amari = q([t["amari"] for t in trials])
    white = q([t["amari_white_only"] for t in trials])
    sdr_all = np.array([t["si_sdr"] for t in trials])        # (시드, 소스)
    base_all = np.array([t["si_sdr_baseline"] for t in trials])
    return {
        "amari_q": amari, "white_q": white,
        "sdr_median": float(np.median(sdr_all)),
        "sdr_worst": float(sdr_all.min()),
        "base_median": float(np.median(base_all)),
        "iters_median": float(np.median([max(t["iters"][:-1]) for t in trials])),
    }
