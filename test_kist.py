from model import load, table, Model
from planner import candidates, allocate

def test_plan_respects_budget_and_caps():
    d = load("missing.csv")  # demo data
    c = candidates(d, Model().fit(table(d)), {"sunscreen", "college"}, set())
    for budget in (1_000_000, 600_000):
        p = allocate(c, budget)
        assert (p.pay_now + p.held).sum() <= budget
        assert (p.price * p.posts <= .25 * budget).all()
        assert (p[p.flag].posts <= 1).all()
