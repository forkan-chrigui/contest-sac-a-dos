import pandas as pd

from src.figures import ecrire_figures


def test_ecrire_figures(tmp_path):
    df = pd.DataFrame({
        "algorithm": ["A", "A", "B", "B"],
        "variant": ["", "", "", ""],
        "family": ["F"] * 4,
        "n": [100] * 4,
        "gap_pct": [0.0, 2.0, 1.0, 3.0],
        "is_optimal": [1, 0, 0, 0],
    })
    ecrire_figures(df, tmp_path)
    assert (tmp_path / "boxplot_ecart.png").exists()
    assert (tmp_path / "optimums.png").exists()