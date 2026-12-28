"""FastICA(순차 추출, deflation)와 전처리 함수.

Hyvarinen & Oja (2000), "Independent Component Analysis: Algorithms and
Applications"의 식에서 새로 구현했다. 배열 모양은 (채널 수, 샘플 수)다.
"""
import numpy as np


def center(X):
    """채널(행)마다 평균을 빼서 중앙화한다. (중앙화한 데이터, 평균)을 돌려준다."""
    mean = X.mean(axis=1, keepdims=True)
    return X - mean, mean


def whiten(Xc):
    """공분산 행렬의 고유값 분해로 백색화한다. (백색화한 데이터, 백색화 행렬 K)."""
    cov = np.cov(Xc)
    d, E = np.linalg.eigh(cov)
    if d.min() <= 1e-12 * d.max():
        raise ValueError("공분산 행렬이 거의 특이행렬이다. 채널이 서로 종속이다.")
    K = E @ np.diag(d ** -0.5) @ E.T  # 대칭 백색화: K = E D^(-1/2) E^T
    return K @ Xc, K


def fastica(Z, max_iter=200, tol=1e-6, seed=0):
    """백색화한 데이터 Z에서 직교 행렬 W를 구한다. Y = W @ Z의 행이 독립성분이다.

    비선형 함수 g(u) = tanh(u)를 쓰고, 성분을 하나씩 찾는다(deflation).
    반환: (W, history). history[i]는 i번째 성분의 반복마다 1 - |<w_old, w_new>| 값이다.
    """
    n, _ = Z.shape
    rng = np.random.default_rng(seed)
    W = np.zeros((n, n))
    history = []
    for i in range(n):
        w = rng.standard_normal(n)
        w /= np.linalg.norm(w)
        dist = []
        d = np.inf
        for _ in range(max_iter):
            u = w @ Z                                          # (샘플 수,)
            g, dg = np.tanh(u), 1.0 - np.tanh(u) ** 2
            w_new = (Z * g).mean(axis=1) - dg.mean() * w       # 고정점 갱신식
            w_new -= W[:i].T @ (W[:i] @ w_new)                 # 앞서 구한 성분과 직교화
            w_new /= np.linalg.norm(w_new)                     # 직교화 뒤에 정규화
            d = 1.0 - abs(w @ w_new)                           # 부호가 뒤집혀도 수렴으로 본다
            dist.append(d)
            w = w_new
            if d < tol:
                break
        else:
            print(f"경고: 성분 {i}가 {max_iter}회 안에 수렴하지 않았다 (마지막 거리 {d:.2e})")
        W[i] = w
        history.append(np.array(dist))
    return W, history


def separate(X, **kwargs):
    """혼합 신호 X(채널 x 샘플)에서 독립성분을 구한다.

    반환: (S_est, W_total, history). S_est = W_total @ (X - 평균)이므로
    혼합 행렬 A를 안다면 W_total @ A가 (순서와 부호만 바뀐) 단위행렬에 가까운지 볼 수 있다.
    """
    Xc, _ = center(X)
    Z, K = whiten(Xc)
    W, history = fastica(Z, **kwargs)
    W_total = W @ K
    return W_total @ Xc, W_total, history
