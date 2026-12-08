from datetime import date

from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py").run(timeout=30)
assert not app.exception and len(app.dataframe) >= 2
quarter_selector = next(widget for widget in app.selectbox if widget.label == "Order quarter")
quarter_selector.select("2026Q1").run()
date_column = next(widget for widget in app.selectbox if widget.label == "Timeline column")
date_column.set_value("order_date").run()
timeline = next(widget for widget in app.date_input if widget.label == "Timeline range")
timeline.set_value((date(2026, 1, 1), date(2026, 3, 31))).run()
assert len(app.dataframe[0].value) == 90

view = next(widget for widget in app.radio if widget.label == "View")
view.set_value("Grouped summary").run()
group_columns = next(widget for widget in app.multiselect if widget.label == "Group by columns")
group_columns.set_value(["supplier"]).run()
assert len(app.dataframe[0].value) == 5
assert "record_count" in app.dataframe[0].value.columns

sort_column = next(widget for widget in app.selectbox if widget.label == "Sort by")
sort_column.set_value("unit_price").run()
sort_order = next(widget for widget in app.radio if widget.label == "Sort order")
sort_order.set_value("Descending").run()
assert app.dataframe[0].value.unit_price.is_monotonic_decreasing
print("PASS Purchase-order timeline, grouping, and sorting")

generic_app = AppTest.from_file("app.py").run(timeout=30)
generic_csv = (
    b"team,amount,event_date\n"
    b"North,10,2024-01-01\n"
    b"South,20,2024-02-01\n"
    b"North,15,2024-03-01\n"
)
generic_app.file_uploader[0].set_value(
    ("events.csv", generic_csv, "text/csv")).run()
assert not generic_app.exception
assert len(generic_app.dataframe) == 1
assert len(generic_app.dataframe[0].value) == 3
assert not any(widget.label == "Order quarter" for widget in generic_app.selectbox)

generic_timeline = next(widget for widget in generic_app.date_input if widget.label == "Timeline range")
generic_timeline.set_value((date(2024, 1, 15), date(2024, 3, 1))).run()
assert len(generic_app.dataframe[0].value) == 2
filter_column = next(widget for widget in generic_app.selectbox if widget.label == "Filter column")
filter_column.set_value("team").run()
filter_values = next(widget for widget in generic_app.multiselect if widget.label == "Values for team")
filter_values.set_value(["South"]).run()
assert len(generic_app.dataframe[0].value) == 1
generic_view = next(widget for widget in generic_app.radio if widget.label == "View")
generic_view.set_value("Grouped summary").run()
generic_groups = next(widget for widget in generic_app.multiselect if widget.label == "Group by columns")
generic_groups.set_value(["team"]).run()
summary = generic_app.dataframe[0].value
assert summary.team.tolist() == ["South"]
assert summary.amount.tolist() == [20]
assert summary.record_count.tolist() == [1]
print("PASS Generic CSV exploration and timeline range")
