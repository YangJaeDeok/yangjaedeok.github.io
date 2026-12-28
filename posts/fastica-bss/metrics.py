"""분리 결과를 정량으로 평가하는 지표.

ICA의 출력은 순서, 부호, 크기가 정해져 있지 않으므로(불확정성), 원 소스와
비교하기 전에 순서와 부호를 맞춘다.
"""
import numpy as np
from scipy.optimize import linear_sum_assignment


def amari_index(P):
    """P = W_total @ A가 '순서와 크기만 바뀐 단위행렬'에 얼마나 가까운지 [0, 1]로 나타낸다.
    0이면 완벽한 분리다."""
    P = np.abs(P)
    n = P.shape[0]
    rows = (P.sum(axis=1) / P.max(axis=1) - 1).sum()
    cols = (P.sum(axis=0) / P.max(axis=0) - 1).sum()
    return (rows + cols) / (2 * n * (n - 1))


def match(S_true, S_est):
    """추정 성분의 순서와 부호를 원 소스에 맞춘다 (헝가리안 방법으로 일대일 대응).

    반환: (재정렬한 추정, |상관계수| 행렬, 대응 순서)
    """
    n = S_true.shape[0]
    a = (S_true - S_true.mean(1, keepdims=True)) / S_true.std(1, keepdims=True)
    b = (S_est - S_est.mean(1, keepdims=True)) / S_est.std(1, keepdims=True)
    C = a @ b.T / a.shape[1]                      # 소스 i와 추정 j의 상관계수
    rows, cols = linear_sum_assignment(-np.abs(C))
    order = cols[np.argsort(rows)]
    signs = np.sign(C[np.arange(n), order])
    return S_est[order] * signs[:, None], np.abs(C), order


def si_sdr(est, ref):
    """스케일 불변 SDR [dB]. est에서 ref와 같은 방향 성분의 비를 잡음 성분과 비교한다."""
    est = est - est.mean()
    ref = ref - ref.mean()
    target = (est @ ref) / (ref @ ref) * ref
    noise = est - target
    return 10 * np.log10((target @ target) / (noise @ noise))


def evaluate(S_true, S_est, X, W_total, A):
    """한 번의 분리 결과를 표 한 행으로 요약한다."""
    S_sorted, _, _ = match(S_true, S_est)
    n = len(S_true)
    sdr = np.array([si_sdr(S_sorted[i], S_true[i]) for i in range(n)])
    # 기준선: 혼합 채널 중 소스 i와 가장 비슷한 채널의 SI-SDR
    base = np.array([max(si_sdr(x, s) for x in X) for s in S_true])
    corr = np.array([np.corrcoef(S_true[i], S_sorted[i])[0, 1] for i in range(n)])
    return {
        "amari": amari_index(W_total @ A),
        "si_sdr": sdr,                 # 소스별 [dB]
        "si_sdr_baseline": base,       # 소스별 [dB]
        "corr": corr,                  # 소스별 상관계수 (부호를 맞춘 뒤라 양수)
    }
