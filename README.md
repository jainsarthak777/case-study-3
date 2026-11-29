# Case 3 — Daily FC P&L monitor and alert digest
Independent local web application. Use Python 3.10 or newer. Setup was verified on Windows with Python 3.13. Analysis and personal WhatsApp drafts work without API credentials. Optional automatic delivery uses Meta's WhatsApp Business Cloud API and may incur message charges. The local setup is intended for single-user evaluation. Use the hosted application above for the live demo, and do not upload sensitive or confidential business data.

## Live deployment

The application is available here:

**[Open the live Case Study 3 application](https://case-study-3-1nwh.vercel.app/)**

## Run (Windows / IDE)
Open `case-3` in your IDE:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:8003. On macOS/Linux, activate with `source .venv/bin/activate`. If Windows activation is blocked, use `.venv\Scripts\python.exe` directly. A fresh virtual environment, dependency install, and full test run took about 90 seconds on the test machine. Download times vary by connection.

Upload `sample_data/prozo_extended.csv` for the full demo. Choose the default FC and optionally a start date to map numbered days to calendar dates. Submit, watch progress, then use **Report section** to view P&L, anomalies, or manager digests. Download the Excel report or open the central dashboard. The report and dashboard show 50 rows at a time. You can close the browser during processing and reopen the result under **Saved jobs**. Jobs survive server restarts. Run `python -m pytest -q` to verify the workflow.

## Original data

- [Original Excel workbook](sample_data/Case%20Study%203.xlsx) contains the target ranges and 100 supplied daily rows. Upload it directly. The parser finds the daily-data header and skips the targets-only worksheet. The six configured expense ranges match the workbook. [Source workbook on Drive](https://docs.google.com/spreadsheets/d/1VNcB_fl2RjUSIG5u1txqebVDYstsV7bX/edit)
- [Original rows as CSV](sample_data/prozo_100_days_reconstructed.csv) were checked against the Excel workbook. [Extended demo CSV](sample_data/prozo_extended.csv) adds a synthetic day with 38% CM2. The smaller `daily_sample.csv` is a regression fixture.
- The [sample Excel report](sample_outputs/report.xlsx) and [JSON results](sample_outputs/result.json) were generated through the web upload in Preview mode. The extended file produces 86 green, 11 yellow, 3 red, and 1 blue day.

| Demo scenario | Day | Expected result |
| --- | --- | --- |
| Clean | 90 | Green, no anomalies |
| CM2 breach | 69 | Red, CM2 9.58% |
| Expense-only breach | 3 | Green, expense anomalies with no margin breaches |
| Suspicious high CM2 | 101 | Blue, CM2 38%, check for underreported costs |

## Rules and workflow

The workflow validates the file, computes CM1, CM2 and each cost ratio with Decimal, applies the rules in `config.json`, retrieves FC history, writes the explanation, and routes the digest. A deterministic pipeline keeps financial results reproducible and explanations traceable to the input. Invalid or duplicate FC/date rows produce an error. Missing costs and zero revenue also fail validation.

An expense outside its inclusive target range is an anomaly. A margin is anomalous when it lies more than three percentage points beyond the nearest edge of its target range. The FC colour uses unrounded CM2. Red is below 12%, yellow is 12% up to 15%, green is 15% through 30%, yellow is above 30% through 33%, and blue requires above 33%. Exact 30% is green to resolve the overlap in the brief. Exact 33% is yellow because blue starts strictly above it.

Insights show the actual values and deviations, rank above-target expenses by excess rupees, and recommend which line to investigate first. The digest includes a colour marker and the previous seven available records’ average CM2. Historical batches produce one digest preview per FC and day. When sending is requested, the latest day per FC in the upload is eligible so a backfill does not send every historical digest.

## WhatsApp delivery

### Personal WhatsApp (default)

The app and monitor load `.env` from the project root at startup. Set the manager's number there using the country code and digits, with an optional leading `+`. The example number below is a placeholder.

```dotenv
WHATSAPP_FC_001_TO=15550100101
```

Restart `python app.py` after editing `.env`. Existing shell variables take precedence over values in the file. If a previous job shows **Not sent** because the number was missing, reupload the file after restarting.

Leave **My WhatsApp (review and send)** selected when uploading. In the completed report, select **Manager digests** and click **Open in WhatsApp**. Use the WhatsApp Web session or app where you're signed in, review the prefilled digest, and press **Send**. The report shows **Draft ready** because the personal account's send status stays in WhatsApp. Choose **Preview only** for a report without draft links. [WhatsApp Click to Chat documentation](https://faq.whatsapp.com/5913398998672934/)

For more managers, add entries under `manager_whatsapp_env` in `config.json`. For example, map `FC-002` to `WHATSAPP_FC_002_TO` and add that variable to `.env`. Both delivery options use this mapping.

### WhatsApp Business (automatic)

1. Set up a WhatsApp Business Platform sender and get its **Phone Number ID** and an access token with `whatsapp_business_messaging` permission. For unattended runs, use a system user token with access to the sender. Add the manager's number to the test recipients list if using Meta's test sender. Send digests to managers who have opted in. [Meta's WhatsApp Business Platform documentation](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview)
2. In WhatsApp Manager, create a utility template named `fc_daily_digest` in **English (US)** (`en_US`). Use the body below with five **positional** variables. Supply example values for each and wait for Meta to approve it. The sender uses the approved template for web uploads and scheduled digests.

```text
Daily P&L digest for your fulfillment center
FC: {{1}}
Reporting day: {{2}}
Margin status: {{3}}
Analysis: {{4}}
Prior records average CM2: {{5}}
Please review your daily P&L report.
```

3. Add the Business credentials to the root `.env` alongside the recipient number, then restart the app. Keep this file private. It is ignored by Git.

```dotenv
WHATSAPP_ACCESS_TOKEN=<Meta access token>
WHATSAPP_PHONE_NUMBER_ID=<numeric phone number ID from Meta>
```

Optionally set `WHATSAPP_TEMPLATE_NAME` or `WHATSAPP_TEMPLATE_LANGUAGE` for another approved template with the same body variables. `WHATSAPP_API_VERSION` defaults to `v25.0`.

Choose **WhatsApp Business (send automatically)** when uploading. Use a test recipient and a single-day file first. The app sends the latest day for each FC in the file, including its margins, anomaly insights, recommendations, and historical CM2 context. Long insights may be shortened in the Business template. The report contains the full digest.

For Business delivery, **Sent** means Meta accepted the message and returned a message ID. Check the recipient's WhatsApp to verify receipt. Missing settings leave analysis and reporting available and result in **Not sent**. Retry a failed Business digest by reuploading the data and selecting WhatsApp Business. SQLite suppresses repeat Business sends of accepted digests for the same recipient during subsequent runs. If a request timed out, check WhatsApp before retrying because Meta may have received it.

The app's request, failure, and retry paths are covered by mocked tests. A live delivery check requires credentials, an approved template, and confirmation in the recipient's WhatsApp.

## Scheduled operation
In a separate terminal, run `python monitor.py`. It loads the same root `.env`, scans `inbox/` at the configured interval, and creates persistent jobs for new CSV/XLSX files. Drop in one completed daily file per FC or a multi-FC file by copying under a temporary extension and then renaming it. The monitor skips completed files with an identical content hash.

With `monitor_whatsapp_mode` set to `personal` in `config.json`, open the completed job under **Saved jobs**, select **Manager digests**, and open the draft. Set it to `business` and add the Cloud API credentials to `.env` for unattended sends. Keep the monitor running to pick up new files. It polls the local inbox and depends on someone or another system depositing the ERP extract. It has no missing-file alert. Retry failed Business digests through the web upload.

## Learning and future improvement
`learn_baseline.py` estimates robust median and median absolute deviation per FC and metric from >=10 historical records. Run `python learn_baseline.py sample_data/prozo_100_days_reconstructed.csv --fc FC-001` to create `learned_baselines.json`; future runs show advisory deviations without changing required rule verdicts. Train on earlier records and validate on later records to avoid leakage. Rule-based defaults work without training. SQLite history persists day-level financial results and delivery records. Extend with versioned rule overrides (approval, reason, effective date), manager feedback, actual-vs-budget variance and seasonal baselines. Manual overrides are a future improvement, as requested for README, not a current feature. Dashboard history replaces same FC/date records on corrected uploads. No real-time multi-process transaction locking for concurrent monitor and identical manual submissions; use one ingestion path in production or introduce a durable central queue. No independent cost-causation inference; recommendations are audit leads, not proven causes.

## Demo walkthrough (under 5 min)
Start app, upload extended fixture, show clean/line-only/red/blue days, inspect anomalies and download workbook; open central dashboard; configure a WhatsApp test recipient and submit a single-day sample. Show delivery status and explain learned advisory model. Record locally; no video or deployed URL included.
