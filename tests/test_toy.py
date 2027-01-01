"""Run with:  python -m pytest tests   (or just:  python tests/test_toy.py)"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "examples"))
import toy_site_selection as toy  # noqa: E402
from augmecon2 import augmecon2, non_dominated, supported_solutions  # noqa: E402


def test_matches_exhaustive_enumeration():
    exact = [(int(a), int(b)) for a, b in toy.brute_force_front()]
    r = max(b for _, b in exact) - min(b for _, b in exact)
    sols, _ = augmecon2(toy.build(), q=r + 1)
    assert sorted((round(s["z1"]), round(s["z2"])) for s in sols) == exact


def test_coarse_grid_returns_only_pareto_points():
    exact = set((int(a), int(b)) for a, b in toy.brute_force_front())
    sols, _ = augmecon2(toy.build(), q=5)
    assert sols and all((round(s["z1"]), round(s["z2"])) in exact for s in sols)
    assert len(non_dominated(sols)) == len(sols)


def test_supported_points_are_a_subset():
    sols, _ = augmecon2(toy.build(), q=30)
    sup = supported_solutions(sols)
    assert 2 <= len(sup) <= len(sols)


if __name__ == "__main__":
    test_matches_exhaustive_enumeration(); test_coarse_grid_returns_only_pareto_points(); test_supported_points_are_a_subset()
    print("all tests passed")
