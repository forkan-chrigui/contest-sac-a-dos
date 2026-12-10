"""Tests unitaires du socle d'évaluation (pytest)."""
import numpy as np
import pytest
from src.knapsack import Instance, total_weight, gain, is_feasible, repair


def make_inst(p, w, c, name="test"):
    p_arr = np.asarray(p, dtype=np.int64)
    w_arr = np.asarray(w, dtype=np.int64)
    return Instance(name=name, n=len(p_arr), c=int(c), p=p_arr, w=w_arr)


INST = make_inst([10, 20, 30, 40], [5, 10, 15, 20], 25)


# ---------- total_weight ----------
def test_total_weight_basic():
    assert total_weight(INST, [1, 0, 1, 0]) == 20


def test_total_weight_empty_and_full():
    assert total_weight(INST, [0, 0, 0, 0]) == 0
    assert total_weight(INST, [1, 1, 1, 1]) == 50


def test_total_weight_returns_int():
    assert isinstance(total_weight(INST, np.array([1, 0, 0, 0])), int)


# ---------- gain ----------
def test_gain_basic():
    assert gain(INST, [0, 1, 0, 1]) == 60


def test_gain_empty_and_full():
    assert gain(INST, [0, 0, 0, 0]) == 0
    assert gain(INST, [1, 1, 1, 1]) == 100


def test_gain_big_values_no_overflow():
    inst_big = make_inst([10**12, 10**12], [1, 1], 10)
    assert gain(inst_big, [1, 1]) == 2 * 10**12


# ---------- is_feasible ----------
def test_feasible_under_capacity():
    assert is_feasible(INST, [1, 1, 0, 0])


def test_feasible_exactly_at_capacity():
    assert is_feasible(INST, [1, 0, 0, 1])  # 5 + 20 = 25 = c


def test_infeasible_over_capacity():
    assert not is_feasible(INST, [1, 0, 1, 1])  # 40 > 25


def test_empty_solution_feasible():
    assert is_feasible(INST, [0, 0, 0, 0])


def test_zero_capacity():
    inst_zero = make_inst(INST.p, INST.w, 0)
    assert is_feasible(inst_zero, [0, 0, 0, 0])
    assert not is_feasible(inst_zero, [1, 0, 0, 0])


# ---------- validation des entrées ----------
def test_non_binary_rejected():
    with pytest.raises(ValueError):
        repair(INST, np.array([0, 2, 0, 0]))


def test_wrong_length_rejected():
    with pytest.raises(ValueError):
        total_weight(INST, [1, 0, 1])


def test_2d_rejected():
    with pytest.raises(ValueError):
        total_weight(INST, [[1, 0], [0, 1]])


# ---------- repair ----------
def test_repair_feasible_unchanged():
    x = np.array([1, 1, 0, 0])
    assert np.array_equal(repair(INST, x), x)


def test_repair_makes_feasible():
    x = np.array([1, 1, 1, 1])
    y = repair(INST, x)
    assert is_feasible(INST, y)


def test_repair_does_not_modify_input():
    x = np.array([1, 1, 1, 1])
    x_copy = x.copy()
    repair(INST, x)
    assert np.array_equal(x, x_copy)


def test_repair_removes_lowest_ratio_first():
    inst_ratio = make_inst([100, 10, 50], [10, 10, 10], 20)
    y = repair(inst_ratio, np.array([1, 1, 1]))
    assert list(y) == [1, 0, 1]  # objet 1 (ratio 1) retiré


def test_repair_only_removes_never_adds():
    x = np.array([1, 1, 1, 1])
    y = repair(INST, x)
    assert np.all(y <= x)


def test_repair_all_zero_when_capacity_zero():
    inst_zero = make_inst(INST.p, INST.w, 0)
    y = repair(inst_zero, np.array([1, 1, 1, 1]))
    assert list(y) == [0, 0, 0, 0]


def test_repair_deterministic():
    x = np.array([1, 1, 1, 1])
    assert np.array_equal(repair(INST, x), repair(INST, x))


def test_repair_zero_weight_items_kept():
    inst_zw = make_inst([5, 50, 1], [0, 10, 10], 10)
    y = repair(inst_zw, np.array([1, 1, 1]))
    assert y[0] == 1 and is_feasible(inst_zw, y)


@pytest.mark.parametrize("seed", range(20))
def test_repair_random_always_feasible(seed):
    rng = np.random.default_rng(seed)
    n = 50
    p = rng.integers(1, 1000, n)
    w = rng.integers(1, 1000, n)
    c = int(w.sum() * 0.3)
    inst_rand = make_inst(p, w, c)
    x = rng.integers(0, 2, n)
    y = repair(inst_rand, x)
    assert is_feasible(inst_rand, y)
    assert set(np.unique(y)) <= {0, 1}
