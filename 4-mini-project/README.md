# Supplier Performance Evaluator Â· AI-38

Procurement teams can compare suppliers for an order quarter, inspect the underlying metrics and generate professional review notes and an improvement email. The dashboard opens with 180 synthetic purchase orders covering five fictional suppliers and two quarters. The prices represent comparable units in one currency.

## Run locally

Use Python 3.11. From this folder run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Upload any CSV to explore its rows. For supplier scoring and AI drafts, use a CSV with the purchase-order schema described below. Copy .env.example to .env and set GROQ_API_KEY, or set the same key in Streamlit Secrets. Review generated text before downloading or sharing it.

## Demo video


https://github.com/user-attachments/assets/6c35a411-f1d3-454a-84e0-807fc5d403d5


<!-- Replace the source with the GitHub user-attachment URL generated when you upload the MP4 in an issue or pull-request comment draft. A repository-relative MP4 path does not play inline in GitHub READMEs. -->
<video src="https://github.com/user-attachments/assets/REPLACE_WITH_VIDEO_ATTACHMENT_ID" controls preload="metadata" width="100%"></video>

## Data and scoring

The data explorer accepts any CSV. It can filter by a selected column, group by one or more columns, summarize numeric fields, and sort the result. Date-like columns are detected from their names or values; select one and specify an inclusive timeline range. If no date-like column is detected, timeline filtering is unavailable.

Supplier scoring requires the same eight headings as data/purchase_orders.csv: `po_id`, `supplier`, `order_date`, `expected_date`, `received_date`, `units_ordered`, `units_rejected`, and `unit_price`. Use ISO dates and leave `received_date` blank for a pending delivery. The quarter is based on `order_date`. Each quarter is evaluated as of its last day. A later receipt is treated as pending at that cutoff. Files without valid purchase-order data remain available in the explorer, but do not show the scorecard or AI review workflow.

Pandas computes delivery as the percentage of eligible orders received on time. Received orders and orders already due are eligible. Quality is 100 minus the percentage of received units rejected. Cost uses the unweighted mean of PO unit prices for each supplier. The lowest mean price earns 100 and the highest earns 0, with linear interpolation. A flat price range earns 100 throughout.

The score is 45% delivery, 35% quality and 20% cost. Missing evidence leaves the score blank. Ties share rank. If several suppliers share the lowest score, the email addresses the alphabetically first. The cost scale depends on the quarterâ€™s supplier mix.

## System architecture and flow

The application is a Streamlit dashboard with a general CSV explorer, a purchase-order scoring layer, and an optional Groq-powered writing layer:

```text
Browser
  -> app.py: load uploaded CSV or bundled purchase-order sample
  -> app.py: detect date-like columns and show filtering, timeline, grouping and sorting controls
  -> if purchase-order schema is valid: metrics.py validates and normalizes orders
  -> metrics.py: calculate quarterly supplier metrics, scores and ranks
  -> app.py: display scorecard and charts
  -> otherwise: keep generic CSV explorer available without supplier scoring
  -> [optional] app.py: user requests review drafts
  -> writing.py: load prompts and send metric-only records to the Groq model
  -> app.py: display drafts and offer text downloads
```

On startup, `app.py` reads the uploaded CSV, or uses `data/purchase_orders.csv` when no file is uploaded. The explorer supports general CSV filtering, date-range selection, grouping and sorting. If the file contains valid purchase-order data, `metrics.py` checks its columns, dates, numeric values and order constraints; after the user selects a quarter, `score_orders` calculates delivery, quality and cost metrics, then derives the weighted score and supplier rank. Files without valid purchase-order data still display in the explorer, while the scorecard and AI review controls are omitted.

Draft generation is optional and begins only when the user selects **Generate review drafts**. The app looks for `GROQ_API_KEY` in the process environment, Streamlit Secrets, or the local `.env` file. `writing.py` combines the prompts in `prompts/` with anonymized metric records and calls the configured Groq model. It generates a review for each supplier, an improvement email for the lowest-ranked eligible supplier, and an aggregate portfolio summary. Supplier names are added to the results locally by the app; they are not included in the model inputs. The drafts are shown for review and can be downloaded as text.

## AI workflow

app.py â†’ CSV validation â†’ quarterly pandas metrics â†’ ranked scorecard â†’ optional Groq drafts â†’ text downloads.

writing.py sends anonymized metrics to Groq using openai/gpt-oss-20b. The three files in prompts/ specify the review, email and portfolio summary. Each supplier review and the selected email receive a single metric record. The summary receives one aggregate record per supplier. Names are attached locally. Use synthetic or public data and review generated claims against the table. Credentials and local secrets files are excluded from Git.

## Verification and deployment

Run `python verify.py` for scoring, validation and mocked Groq tests. Run `python verify_ui.py` for the interactive Streamlit check. See test-log.md for results, the prompt revision and two hand calculations.

Live app link: pending deployment. To publish, push this repository to GitHub, select its main branch and app.py in Streamlit Community Cloud, set GROQ_API_KEY in the app secrets and generate drafts using the sample. A live API response and hosted deployment have not been verified.

