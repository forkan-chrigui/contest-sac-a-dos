"""Tests unitaires du socle d'évaluation (pytest)."""
import numpy as np
import pytest
from evaluation import total_weight, gain, is_feasible, repair

P = np.array([10, 20, 30, 40])
W = np.array([5, 10, 15, 20])
C = 25


# ---------- total_weight ----------
def test_total_weight_basic():
    assert total_weight([1, 0, 1, 0], W) == 20

def test_total_weight_empty_and_full():
    assert total_weight([0, 0, 0, 0], W) == 0
    assert total_weight([1, 1, 1, 1], W) == 50

def test_total_weight_returns_int():
    assert isinstance(total_weight(np.array([1, 0, 0, 0]), W), int)

# ---------- gain ----------
def test_gain_basic():
    assert gain([0, 1, 0, 1], P) == 60

def test_gain_empty_and_full():
    assert gain([0, 0, 0, 0], P) == 0
    assert gain([1, 1, 1, 1], P) == 100

def test_gain_big_values_no_overflow():
    p = np.array([10**12, 10**12], dtype=np.int64)
    assert gain([1, 1], p) == 2 * 10**12

# ---------- is_feasible ----------
def test_feasible_under_capacity():
    assert is_feasible([1, 1, 0, 0], W, C)

def test_feasible_exactly_at_capacity():
    assert is_feasible([1, 0, 0, 1], W, C)      # 5 + 20 = 25 = C

def test_infeasible_over_capacity():
    assert not is_feasible([1, 0, 1, 1], W, C)  # 40 > 25

def test_empty_solution_feasible():
    assert is_feasible([0, 0, 0, 0], W, C)

def test_zero_capacity():
    assert is_feasible([0, 0, 0, 0], W, 0)
    assert not is_feasible([1, 0, 0, 0], W, 0)

# ---------- validation des entrées ----------
def test_non_binary_rejected():
    with pytest.raises(ValueError):
        gain([0, 2, 0, 0], P)

def test_wrong_length_rejected():
    with pytest.raises(ValueError):
        total_weight([1, 0, 1], W)

def test_2d_rejected():
    with pytest.raises(ValueError):
        is_feasible([[1, 0], [0, 1]], W, C)

# ---------- repair ----------
def test_repair_feasible_unchanged():
    x = np.array([1, 1, 0, 0])
    assert np.array_equal(repair(x, P, W, C), x)

def test_repair_makes_feasible():
    x = np.array([1, 1, 1, 1])
    y = repair(x, P, W, C)
    assert is_feasible(y, W, C)

def test_repair_does_not_modify_input():
    x = np.array([1, 1, 1, 1])
    x_copy = x.copy()
    repair(x, P, W, C)
    assert np.array_equal(x, x_copy)

def test_repair_removes_lowest_ratio_first():
    p = np.array([100, 10, 50])
    w = np.array([10, 10, 10])
    y = repair(np.array([1, 1, 1]), p, w, 20)
    assert list(y) == [1, 0, 1]          # l'objet 1 (ratio 1) est retiré

def test_repair_only_removes_never_adds():
    x = np.array([1, 1, 1, 1])
    y = repair(x, P, W, C)
    assert np.all(y <= x)

def test_repair_all_zero_when_capacity_zero():
    y = repair(np.array([1, 1, 1, 1]), P, W, 0)
    assert list(y) == [0, 0, 0, 0]

def test_repair_deterministic():
    x = np.array([1, 1, 1, 1])
    assert np.array_equal(repair(x, P, W, C), repair(x, P, W, C))

def test_repair_refill_improves_or_equal_and_feasible():
    p = np.array([60, 100, 120, 5])
    w = np.array([10, 20, 30, 1])
    x = np.array([1, 1, 1, 0])           # poids 60 > 50
    y0 = repair(x, p, w, 50)
    y1 = repair(x, p, w, 50, refill=True)
    assert is_feasible(y1, w, 50)
    assert gain(y1, p) >= gain(y0, p)

def test_repair_zero_weight_items_kept():
    p = np.array([5, 50, 1])
    w = np.array([0, 10, 10])
    y = repair(np.array([1, 1, 1]), p, w, 10)
    assert y[0] == 1 and is_feasible(y, w, 10)

@pytest.mark.parametrize("seed", range(20))
def test_repair_random_always_feasible(seed):
    rng = np.random.default_rng(seed)
    n = 50
    p = rng.integers(1, 1000, n)
    w = rng.integers(1, 1000, n)
    c = int(w.sum() * 0.3)
    x = rng.integers(0, 2, n)
    for refill in (False, True):
        y = repair(x, p, w, c, refill=refill)
        assert is_feasible(y, w, c)
        assert set(np.unique(y)) <= {0, 1}
