"""Run from the project directory with python verify.py."""
from io import StringIO
from unittest.mock import Mock, patch

import pandas as pd
from metrics import COLUMNS, read_orders, score_orders
from writing import build_report, generate


def fixture(**changes):
    row = dict(zip(COLUMNS, ["1","A","2026-01-01","2026-01-10","2026-01-10",100,2,10]))
    return pd.DataFrame([{**row, **changes}])


def load(frame):
    return read_orders(StringIO(frame.to_csv(index=False)))


for label, frame in [
    ("Missing price column",fixture().drop(columns="unit_price")),
    ("Empty table",fixture().iloc[:0]),
    ("Duplicate ID",pd.concat([fixture(),fixture()])),
    ("Invalid receipt date",fixture(received_date="bad")),
    ("Negative price",fixture(unit_price=-1)),
    ("Excess rejections",fixture(units_rejected=110)),
    ("Zero units",fixture(units_ordered=0)),
    ("Receipt before order",fixture(received_date="2025-12-31")),
    ("Pending order with rejections",fixture(received_date="")),
]:
    try:
        load(frame)
    except ValueError:
        print("PASS", label)
    else:
        raise AssertionError(label)

one = score_orders(load(fixture()), "2026Q1").iloc[0]
assert abs(one.score - 99.3) < 1e-9
print("PASS Single order and equal-price rule")
for due, eligible in [("2026-01-10",1), ("2026-04-01",0)]:
    pending = score_orders(load(fixture(received_date="",units_rejected=0,expected_date=due)), "2026Q1").iloc[0]
    assert pending.eligible == eligible and pd.isna(pending.score)
    print("PASS Pending order due",due)
scores = score_orders(read_orders("data/purchase_orders.csv"), "2026Q1")
assert scores.loc["Alder","score"] == 100
assert abs(scores.loc["Birch","score"] - 78.76764706) < 1e-7
print("PASS Sample hand calculations")
with patch("writing.requests.post") as post:
    post.return_value = Mock()
    for invalid in ["", "{}", '{"text":" "}', "[]"]:
        post.return_value.json.return_value = {"choices":[{"message":{"content":invalid}}]}
        try:
            generate("review", {}, "test")
        except ValueError:
            continue
        raise AssertionError(invalid)
    print("PASS Invalid AI outputs")
    post.return_value.json.return_value = {"choices":[{"message":{"content":'{"text":"Mock draft"}'}}]}
    reviews,email,summary = build_report(scores,"2026Q1","test")
    assert reviews.count("Mock draft") == 5 and "Linden" in email and summary == "Mock draft"
    assert all("Linden" not in str(c.kwargs["json"]) for c in post.call_args_list)
    print("PASS Mock review pipeline and supplier anonymization")
