import pandas as pd
import pytest

from src.anonymization import (column_loss, generalize, generalize_column,
                               lattice_anonymize, manual_anonymize, violating_mask)
from src.metrics import k_anonymity, l_diversity, privacy_report, t_closeness

QI = ["age", "sex"]


@pytest.fixture
def toy():
    # class (30,M): 3 record, income khác nhau; class (41,F): 2 record cùng income; (55,M): 1 record
    return pd.DataFrame({
        "age": [30, 30, 30, 41, 41, 55],
        "sex": ["Male", "Male", "Male", "Female", "Female", "Male"],
        "income": ["<=50K", ">50K", "<=50K", ">50K", ">50K", "<=50K"],
    })


def test_k_anonymity(toy):
    assert k_anonymity(toy, QI) == 1
    assert k_anonymity(toy[toy.age != 55], QI) == 2


def test_l_diversity(toy):
    l = l_diversity(toy, QI, "income")
    assert l[(30, "Male")] == 2 and l[(41, "Female")] == 1 and l.min() == 1


def test_t_closeness_binary_is_abs_diff(toy):
    t = t_closeness(toy, QI, "income")
    overall_pos = 3 / 6
    assert t[(41, "Female")] == pytest.approx(abs(1.0 - overall_pos))
    assert t[(30, "Male")] == pytest.approx(abs(1 / 3 - overall_pos))


def test_privacy_report_risk(toy):
    r = privacy_report(toy, QI, "income")
    assert r["max_reid_risk"] == 1.0
    assert r["avg_reid_risk"] == pytest.approx(3 / 6)
    assert r["unique_records_pct"] == pytest.approx(100 / 6)


def test_generalize_age_and_star():
    s = pd.Series([17, 37, 90])
    assert list(generalize_column(s, "age", 2)) == ["10-19", "30-39", "90-99"]
    assert list(generalize_column(s, "age", 4)) == ["*", "*", "*"]


def test_generalize_hierarchy_is_monotone():
    edu = pd.Series(["Masters", "Bachelors", "9th"])
    assert list(generalize_column(edu, "education", 2)) == ["Higher-Education"] * 2 + ["Below-HS"]
    assert list(generalize_column(edu, "education", 3)) == ["*"] * 3


def test_loss_bounds():
    s = pd.Series([17, 50, 90])
    assert column_loss(s, "age", 0, s).sum() == 0
    assert list(column_loss(s, "age", 4, s)) == [1, 1, 1]


def test_violating_mask_suppresses_k_and_l(toy):
    gen = generalize(toy, {"age": 0, "sex": 0})
    assert list(violating_mask(gen, QI, "income", k=2, l=1)) == [False] * 5 + [True]
    assert list(violating_mask(gen, QI, "income", k=2, l=2)) == [False] * 3 + [True] * 3


def test_lattice_result_satisfies_constraints(toy):
    big = pd.concat([toy.assign(education="HS-grad", marital_status="Never-married",
                                occupation="Sales", native_country="Vietnam")] * 3,
                    ignore_index=True)
    qi = ["age", "sex", "education", "marital_status", "occupation", "native_country"]
    res = lattice_anonymize(big, qi, "income", k=4, l=2, max_suppression=0.0)
    assert res.n_suppressed == 0
    assert k_anonymity(res.released, qi) >= 4
    assert l_diversity(res.released, qi, "income").min() >= 2


def test_lattice_raises_when_infeasible(toy):
    qi = ["age", "sex"]
    with pytest.raises(ValueError):
        # chỉ 6 record -> không thể đạt k=10 mà không suppress
        lattice_anonymize(toy, qi, "income", k=10, l=1, max_suppression=0.0)


def test_manual_never_leaks_violating_class():
    df = pd.DataFrame({"age": [37] * 5 + [80], "sex": ["Male"] * 6,
                       "education": ["Masters"] * 6, "marital_status": ["Divorced"] * 6,
                       "occupation": ["Sales"] * 6, "native_country": ["Vietnam"] * 6,
                       "income": [">50K", "<=50K"] * 3})
    res = manual_anonymize(df, list(df.columns[:-1]), "income", k=5, l=2)
    assert res.n_suppressed == 1 and 5 not in res.released.index


# ------------------------------------------------------------------ phần cuối kỳ
QI6 = ["age", "sex", "education", "marital_status", "occupation", "native_country"]


@pytest.fixture
def skewed():
    """60 record: nhóm 'Female' 100% <=50K (t lớn), nhóm 'Male' cân bằng."""
    rows = []
    for i in range(30):
        rows.append([20 + i, "Female", "HS-grad", "Never-married", "Sales", "Vietnam", "<=50K"])
        rows.append([20 + i, "Male", "Masters", "Divorced", "Sales", "Vietnam",
                     ">50K" if i % 2 else "<=50K"])
    return pd.DataFrame(rows, columns=QI6 + ["income"])


def test_violating_mask_t(skewed):
    gen = generalize(skewed, {"age": 4, "sex": 0, "education": 0, "marital_status": 0,
                              "occupation": 0, "native_country": 0})
    # toàn bảng 75% <=50K: nhóm Female t = |1 - 0.75| = 0.25, nhóm Male t = 0.25
    assert not violating_mask(gen, QI6, "income", k=2, l=1, t=0.25).any()
    assert violating_mask(gen, QI6, "income", k=2, l=1, t=0.2).all()


def test_lattice_t_constraint_holds(skewed):
    res = lattice_anonymize(skewed, QI6, "income", k=5, l=2, max_suppression=0.0, t=0.1)
    assert res.n_suppressed == 0
    assert t_closeness(res.released, QI6, "income").max() <= 0.1 + 1e-9


def test_weighted_loss_changes_choice_not_constraints(skewed):
    w = {c: 1.0 for c in QI6}
    w["age"] = 100.0                 # tuổi rất quan trọng -> tránh làm mờ tuổi
    plain = lattice_anonymize(skewed, QI6, "income", k=2, l=1, max_suppression=0.0)
    heavy = lattice_anonymize(skewed, QI6, "income", k=2, l=1, max_suppression=0.0, weights=w)
    assert heavy.levels["age"] <= plain.levels["age"]
    assert k_anonymity(heavy.released, QI6) >= 2


def test_mondrian_satisfies_k_l_t_without_suppression(skewed):
    from src.mondrian import mondrian_anonymize
    for t in [None, 0.2]:
        res = mondrian_anonymize(skewed, QI6, "income", k=5, l=2, t=t)
        assert res.n_suppressed == 0 and len(res.released) == len(skewed)
        assert k_anonymity(res.released, QI6) >= 5
        assert l_diversity(res.released, QI6, "income").min() >= 2
        if t is not None:
            assert t_closeness(res.released, QI6, "income").max() <= t + 1e-9
        # mỗi vùng Mondrian là đúng một equivalence class (các vùng không trùng nhãn)
        assert res.released.groupby(QI6).ngroups == res.nodes_evaluated


def test_mondrian_labels_cover_original(skewed):
    from src.mondrian import mondrian_anonymize
    res = mondrian_anonymize(skewed, QI6, "income", k=5, l=1)
    for a, lab in zip(skewed["age"], res.released["age"]):
        if lab != "*":
            lo, _, hi = lab.partition("-")
            assert int(lo) <= a <= int(hi or lo)
