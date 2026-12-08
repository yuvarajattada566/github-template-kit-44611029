import numpy as np
import pandas as pd

COLUMNS = "po_id supplier order_date expected_date received_date units_ordered units_rejected unit_price".split()


def read_orders(source):
    df = pd.read_csv(source, dtype=str, keep_default_na=False, skip_blank_lines=True)
    missing = set(COLUMNS) - set(df)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    df = df[COLUMNS].apply(lambda col: col.str.strip())
    if df.empty or df.po_id.eq("").any() or df.supplier.eq("").any() or df.po_id.duplicated().any():
        raise ValueError("Provide orders with unique, nonblank PO IDs and a supplier on every row.")
    for col in COLUMNS[2:5]:
        dates = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
        if (dates.isna() & (df[col].ne("") | (col != "received_date"))).any():
            raise ValueError(f"Use YYYY-MM-DD in {col}. Only received_date may be blank.")
        df[col] = dates
    if ((df.expected_date < df.order_date) | (df.received_date < df.order_date)).any():
        raise ValueError("Delivery dates must be on or after the order date.")
    for col in COLUMNS[5:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if not np.isfinite(df[col]).all() or df[col].lt(0).any():
            raise ValueError(f"{col} must contain finite, nonnegative numbers.")
    if (df.units_ordered.mod(1).ne(0) | df.units_rejected.mod(1).ne(0) |
            df.units_ordered.le(0) | df.units_rejected.gt(df.units_ordered)).any():
        raise ValueError("Use whole units, positive orders and rejections within the ordered quantity.")
    if (df.received_date.isna() & df.units_rejected.ne(0)).any():
        raise ValueError("An unreceived order must have zero rejected units.")
    return df


def score_orders(df, quarter):
    period = pd.Period(quarter, freq="Q")
    orders = df[df.order_date.dt.to_period("Q") == period].copy()
    cutoff = period.end_time
    received = orders.received_date.le(cutoff)
    orders["due_or_received"] = received | orders.expected_date.le(cutoff)
    orders["on_time"] = received & orders.received_date.le(orders.expected_date)
    orders["inspected"] = orders.units_ordered.where(received, 0)
    orders["rejected"] = orders.units_rejected.where(received, 0)
    g = orders.groupby("supplier").agg(orders=("po_id","size"), eligible=("due_or_received","sum"),
        on_time=("on_time","sum"), inspected=("inspected","sum"), rejected=("rejected","sum"),
        avg_price=("unit_price","mean"))
    g["delivery_pct"] = 100 * g.on_time / g.eligible.replace(0, np.nan)
    g["reject_pct"] = 100 * g.rejected / g.inspected.replace(0, np.nan)
    span = g.avg_price.max() - g.avg_price.min()
    g["cost_pct"] = 100 if span == 0 else 100 * (g.avg_price.max() - g.avg_price) / span
    g["score"] = .45*g.delivery_pct + .35*(100-g.reject_pct) + .20*g.cost_pct
    g["rank"] = g.score.rank(method="min", ascending=False).astype("Int64")
    return g.sort_values(["score","supplier"], ascending=[False,True], na_position="last")
