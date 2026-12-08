# Verification record

The following checks passed locally on the supplied implementation. Reproduce with `python verify.py`.

| Input | Observed outcome |
|---|---|
| Missing unit_price | Rejected |
| Headers without rows | Rejected |
| Duplicate PO ID | Rejected |
| Malformed received_date | Rejected |
| Negative price | Rejected |
| Rejected units above ordered quantity | Rejected |
| Zero ordered units | Rejected |
| Receipt before order | Rejected |
| Pending delivery with rejected units | Rejected |
| Single order, 100 units, 2 rejected, on time | Score 99.3 with full cost credit |
| Pending and overdue at cutoff | Counted in delivery denominator, unranked without inspections |
| Pending and due after cutoff | Excluded from delivery denominator, unranked |
| Q1 sample | Both reference scores matched |
| Four malformed or empty Groq response bodies | Clear validation error in each case |
| Mock provider on Q1 sample | Five reviews, email for Linden, one summary. Supplier name excluded from requests |

## Hand checks for 2026 Q1

Alder delivered 18 of 18 eligible orders on time, rejected 0 of 1,800 units and averaged 10 per unit. Quarterly supplier mean prices ranged from 10 to 14. All components are 100, giving a score of **100.00**.

Birch delivered 11 of 17 eligible orders on time, rejected 17 of 1,700 units and averaged 11 per unit. Delivery is 64.7059, quality is 99 and cost is 100 × (14 − 11) / 4 = 75. The weighted score is 0.45 × 64.7059 + 0.35 × 99 + 0.20 × 75 = **78.77**.

## Prompt revision and retest

The original supplier-review prompt asked the model to mention missing evidence. The revised prompt explicitly asks it to identify an unranked supplier and request missing evidence when rank is null. The mocked pipeline passed before and after this one change. A mock cannot measure writing quality, so any improvement in live output is unverified.

## Runtime checks

The sample dashboard entry point completed in bare mode. The interactive AppTest run stalled in Windows asyncio socket initialization before it could exercise the page. The live Groq test and Community Cloud smoke test remain pending.
