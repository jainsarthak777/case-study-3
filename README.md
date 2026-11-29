# Daily FC P&L Monitor & Alert Digest

**Prozo | Entrepreneur in Residence (Agentic AI) — Case Study 3**

An automated financial monitoring application that calculates daily fulfilment centre profitability, detects cost anomalies, generates actionable insights, and delivers colour-coded performance digests to FC managers.

**Python · FastAPI · SQLite · OpenPyXL · WhatsApp Business Cloud API**

---

## 1. Project Overview

Every Prozo fulfilment centre (FC) generates daily revenue and operational cost data. Leadership needs to identify declining margins, understand which cost components are responsible, and notify the appropriate FC manager without waiting for manual spreadsheet reviews.

The **Daily FC P&L Monitor & Alert Digest** automates this process.

The application processes daily financial data, calculates contribution margins, evaluates cost performance against configurable target ranges, identifies anomalies, and generates plain-language explanations with recommended actions.

It also maintains historical FC performance, provides a central dashboard, and supports WhatsApp-based manager notifications.

### Key Objectives

- Automate daily FC profitability monitoring.
- Calculate CM1 and CM2 in absolute values and percentages.
- Identify cost-line and contribution-margin deviations.
- Assign colour-coded FC performance statuses.
- Generate actionable anomaly explanations.
- Maintain historical performance records.
- Deliver daily performance digests to FC managers.
- Provide a central dashboard for monitoring multiple FCs.

---

## 2. Key Features

### Financial Analysis
- Automated CM1 and CM2 calculations.
- Individual cost-line percentages of revenue.
- Configurable financial target ranges.
- Decimal-based financial calculations.
- Daily and FC-level performance analysis.

### Anomaly Detection
- Cost-line target breach detection.
- CM1 and CM2 deviation detection.
- Red, Yellow, Green and Blue FC classifications.
- Detection of suspiciously high CM2 values.
- Identification of major cost contributors.

### AI-Assisted Insights
- Plain-language explanations of financial anomalies.
- Deviation calculations against target ranges.
- Ranking of above-target expenses by excess monetary impact.
- Recommended investigation actions.
- Historical performance context in manager digests.

*The current implementation uses deterministic rules and generated explanations, not an external LLM.*

### Historical Monitoring
- Persistent FC performance history using SQLite.
- Previous seven available records' average CM2.
- Historical daily digest generation.
- Advisory statistical baselines using median and median absolute deviation.

### WhatsApp Notifications
- Personal WhatsApp message drafts.
- Optional automatic WhatsApp Business Cloud API delivery.
- FC-specific manager recipient configuration.
- Duplicate delivery suppression for accepted Business messages.

### Dashboard and Reporting
- Central FC performance dashboard.
- Daily P&L reports.
- Anomaly logs.
- Manager digest previews.
- Downloadable Excel reports.
- Persistent processing jobs.

### Scheduled Monitoring
- Automatic CSV/XLSX ingestion from a local inbox.
- Configurable monitoring interval.
- Duplicate file detection using content hashes.
- Persistent background jobs.

---

## 3. Run Locally (Windows / IDE)

The application is designed to run locally using Python. Financial analysis and personal WhatsApp drafts work without external API credentials.

### Prerequisites

- Python 3.10 or newer.
- Git (if cloning the repository).
- Internet access for initial dependency installation.

### Step 1: Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd case-3
```

Alternatively, open the `case-3` folder directly in VS Code or PyCharm.

### Step 2: Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 3: Activate the Environment

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5: Start the Application

```bash
python app.py
```

Open the application:

```text
http://127.0.0.1:8003
```

### Step 6: Upload Financial Data

Upload a CSV or Excel file containing daily FC financial information.

The application supports:

- Day
- Revenue
- Manpower Cost
- Packaging Cost
- Power & Fuel
- FC Rent
- Equipment Rentals
- Overheads

Select the FC and optionally provide a start date to map numbered days to calendar dates.

Submit the job and monitor its processing progress.

### Step 7: Review Results

Once processing completes:

1. Open the Report section.
2. Review daily P&L calculations.
3. Inspect detected anomalies.
4. Review manager digest previews.
5. Download the generated Excel report.
6. Open the central dashboard to review FC performance.

You can close the browser during processing and reopen the saved job later, provided the application and local runtime data remain available.

### Step 8: Stop the Application

Press `Ctrl + C` in the terminal.

### Alternative Windows Execution

If PowerShell blocks environment activation:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

### Run Automated Tests

```bash
python -m pytest -q
```

The original development README reports that a fresh environment setup and full test run took approximately 90 seconds on its test machine. Actual installation time depends on the system and network.

---

## 4. System Architecture

The application follows a deterministic financial processing pipeline with separate components for data ingestion, financial calculations, anomaly detection, historical analysis, reporting, and notification delivery.

### Processing Workflow

```mermaid
flowchart TD
    A[CSV / Excel Upload] --> B[FastAPI Application]
    B --> C[Input Validation]
    C --> D[Background Processing]

    D --> E[Financial Data Extraction]
    E --> F[Data Normalization]

    F --> G[Financial Calculation Engine]

    G --> H[CM1 and CM2]
    G --> I[Cost Percentages]

    H --> J[Anomaly Detection]
    I --> J

    J --> K[Business Rules and Colour Classification]

    K --> L[Historical FC Data]
    L --> M[Insight Generation]

    M --> N[Manager Digest]

    N --> O[WhatsApp Delivery]
    N --> P[Excel Report]

    P --> Q[Central Dashboard]
    O --> R[Delivery Status]
```

### Main Components

| Component | Responsibility |
|---|---|
| `app.py` | FastAPI application, uploads, background jobs, progress tracking, reporting and dashboard routes |
| `engine.py` | Data extraction, financial calculations, anomaly detection, historical processing, insights, WhatsApp delivery and Excel generation |
| `config.json` | Financial targets, margin tolerance, FC configuration and monitoring settings |
| `monitor.py` | Scheduled local inbox monitoring and automated file ingestion |
| `learn_baseline.py` | Historical statistical baseline estimation |
| `templates/index.html` | Main application interface |
| `templates/dashboard.html` | Central FC performance dashboard |
| `tests/` | Automated application and engine tests |

---

## 5. Technology Stack and Design Decisions

| Technology | Purpose |
|---|---|
| Python | Core application and financial logic |
| FastAPI | Backend web framework |
| HTML, CSS, JavaScript | Frontend interface |
| Jinja2 | HTML templating |
| OpenPyXL | Excel processing and report generation |
| SQLite | Historical financial records, jobs and delivery tracking |
| Decimal | Financial calculation precision |
| Requests | WhatsApp Business API communication |
| python-dotenv | Environment variable management |
| ThreadPoolExecutor | Background processing |
| Pytest | Automated testing |

### Why This Approach?

The problem involves recurring financial calculations, configurable business rules, anomaly detection, and operational notifications.

A deterministic Python-based architecture was selected to make financial calculations reproducible and explanations traceable to the underlying input data.

- **FastAPI:** Provides lightweight APIs and document-upload functionality.
- **OpenPyXL:** Supports Excel input and downloadable financial reports.
- **Decimal:** Avoids floating-point precision problems in financial calculations.
- **SQLite:** Maintains historical FC records and job information without requiring a separate database server.
- **Requests:** Integrates with the WhatsApp Business Cloud API.
- **ThreadPoolExecutor:** Allows financial processing to happen outside the upload request.

The system separates financial computation from insight generation and notification delivery. This makes it easier to modify business rules without changing the underlying financial calculations.

---

## 6. Financial Calculations and Business Rules

All financial calculations use Decimal arithmetic.

### 6.1 CM1 Calculation

CM1 represents revenue remaining after manpower and packaging costs.

```text
CM1 = Revenue - Manpower Cost - Packaging Cost
```

```text
CM1 % = (CM1 / Revenue) × 100
```

### 6.2 CM2 Calculation

CM2 represents revenue remaining after all operational costs.

```text
CM2 = CM1
      - Power & Fuel
      - FC Rent
      - Equipment Rentals
      - Overheads
```

```text
CM2 % = (CM2 / Revenue) × 100
```

### 6.3 Cost Percentage Calculation

Each cost component is expressed as a percentage of revenue.

```text
Cost % = (Individual Cost / Revenue) × 100
```

The application calculates percentages for:

- Manpower
- Packaging
- Power & Fuel
- FC Rent
- Equipment Rentals
- Overheads

### 6.4 Configurable Target Ranges

The default business targets are maintained in `config.json`.

| Metric | Minimum | Maximum |
|---|---:|---:|
| Manpower | 25% | 27% |
| Packaging | 5% | 7% |
| Power & Fuel | 10% | 12% |
| FC Rent | 15% | 18% |
| Equipment Rentals | 5% | 8% |
| Overheads | 10% | 12% |
| CM1 | 65% | 70% |
| CM2 | 15% | 30% |

The margin deviation tolerance is configurable and defaults to ±3 percentage points.

### 6.5 Margin Anomaly Detection

A CM1 or CM2 margin is considered anomalous when it falls more than three percentage points beyond the nearest boundary of its target range.

Cost-line anomalies occur when the calculated percentage falls outside the inclusive target range.

The application also checks missing cost values and zero revenue during input validation.

---

## 7. FC Colour Classification

Each FC receives a daily performance classification based on its unrounded CM2 percentage.

| Colour | CM2 Range | Interpretation |
|---|---|---|
| 🔴 Red | Below 12% | Critical margin performance |
| 🟡 Yellow | 12% to below 15% | Below target |
| 🟢 Green | 15% to 30% | Within target |
| 🟡 Yellow | Above 30% through 33% | Above normal target range |
| 🔵 Blue | Above 33% | Suspiciously high margin; investigate possible underreported costs |

The boundary rules are deliberate:

- Exactly 30% is Green.
- Exactly 33% is Yellow.
- Blue starts strictly above 33%.

The classification uses unrounded CM2 to avoid incorrect boundary decisions caused by display rounding.

---

## 8. Anomaly Detection and Insight Generation

The application identifies anomalies by evaluating each cost component and contribution margin against its configured business rules.

### Anomaly Identification

For every detected anomaly, the system records:

- Reporting date.
- FC identifier.
- Affected line item.
- Actual percentage of revenue.
- Target range.
- Deviation.
- Anomaly status.

### Financial Impact Analysis

Above-target expenses are ranked by their excess monetary impact.

This helps identify which expense categories should be investigated first instead of treating every breach equally.

### Plain-Language Insights

The application generates explanations containing:

- Actual financial values.
- Deviation from target ranges.
- Breaching cost components.
- Major cost contributors.
- Recommended investigation actions.

For example, an insight can explain that an FC's CM2 has fallen below its target and identify manpower and power costs as the primary expense lines to investigate.

These recommendations are audit leads based on financial deviations. They are not independent proof of the underlying operational cause.

---

## 9. Historical Memory and Learning

The system maintains historical FC performance to provide context beyond the current day's financial data.

### 9.1 Historical Memory

SQLite stores day-level financial records and notification delivery information.

The application uses historical records to:

- Retrieve previous FC performance.
- Calculate the average CM2 of the previous seven available records.
- Add historical context to manager digests.
- Generate historical digest previews.
- Maintain performance information across application restarts.

Corrected uploads replace existing dashboard history for the same FC and date.

### 9.2 Advisory Baseline Learning

The project includes `learn_baseline.py`, which estimates historical statistical baselines for individual FCs.

It uses:

- Median.
- Median Absolute Deviation (MAD).

The baseline calculation requires at least ten historical records per FC and metric.

The resulting `learned_baselines.json` provides advisory deviations in future analysis without changing the required business-rule verdicts.

Rule-based monitoring continues to work without baseline training.

### 9.3 Avoiding Historical Data Leakage

Historical baseline training should use earlier records, while validation should use later records.

This prevents future financial information from influencing the historical baseline used to evaluate past performance.

### 9.4 How the System Could Become Smarter

With additional development, the historical intelligence layer could be extended through:

- Versioned business-rule overrides.
- Manager feedback on anomaly recommendations.
- Approved manual corrections with reasons and effective dates.
- Actual-versus-budget comparisons.
- Seasonal performance baselines.
- Historical cost trend analysis.
- FC-specific performance thresholds.

Manual overrides and manager feedback are proposed future improvements, not currently implemented capabilities.

---

## 10. WhatsApp Delivery

The application supports two WhatsApp notification methods.

### 10.1 Personal WhatsApp (Default)

The personal WhatsApp option creates a prefilled message that the manager reviews and sends manually.

No WhatsApp Business API credentials are required.

The application loads the root `.env` file at startup.

Configure the manager's phone number using the country code and digits:

```dotenv
WHATSAPP_FC_001_TO=15550100101
```

The example number is a placeholder.

Restart the application after changing `.env`.

Existing shell environment variables take precedence over values loaded from the file.

### Sending a Personal WhatsApp Digest

1. Select **My WhatsApp (review and send)** during upload.
2. Wait for the financial processing job to complete.
3. Open the Report section.
4. Select **Manager digests**.
5. Click **Open in WhatsApp**.
6. Review the prefilled message in WhatsApp Web or the application.
7. Press Send.

The application displays **Draft ready** because the actual sending action happens through the user's WhatsApp session.

Choose **Preview only** when a digest preview is required without creating WhatsApp draft links.

For additional managers, add mappings under `manager_whatsapp_env` in `config.json` and define the corresponding recipient variables in `.env`.

Documentation: [WhatsApp Click to Chat](https://faq.whatsapp.com/5913398998672934/)

### 10.2 WhatsApp Business (Automatic Delivery)

The application also supports automatic delivery through Meta's WhatsApp Business Cloud API.

This option requires a configured WhatsApp Business Platform sender.

#### Prerequisites

- WhatsApp Business Platform access.
- Phone Number ID.
- Access token with `whatsapp_business_messaging` permission.
- Approved utility message template.
- Recipient consent and applicable WhatsApp messaging permissions.

Documentation: [Meta WhatsApp Business Platform](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview)

#### Configure the Message Template

Create a utility template named:

```text
fc_daily_digest
```

Language:

```text
en_US
```

Template body:

```text
Daily P&L digest for your fulfillment center

FC: {{1}}
Reporting day: {{2}}
Margin status: {{3}}
Analysis: {{4}}
Prior records average CM2: {{5}}

Please review your daily P&L report.
```

Use five positional variables and wait for Meta's approval.

#### Configure Environment Variables

Add the following to the root `.env`:

```dotenv
WHATSAPP_ACCESS_TOKEN=<Meta access token>
WHATSAPP_PHONE_NUMBER_ID=<numeric phone number ID>
WHATSAPP_FC_001_TO=<manager recipient number>
```

Optional configuration:

```dotenv
WHATSAPP_TEMPLATE_NAME=fc_daily_digest
WHATSAPP_TEMPLATE_LANGUAGE=en_US
WHATSAPP_API_VERSION=v25.0
```

Keep all credentials private. Never commit `.env` to the repository.

#### Send Automatic Digests

1. Configure the WhatsApp Business credentials.
2. Restart the application.
3. Select **WhatsApp Business (send automatically)**.
4. Upload a single-day file using a test recipient first.
5. Review the delivery status.

The application sends the latest available reporting day for each FC in the submitted file.

Long insights may be shortened in the WhatsApp template. The complete analysis remains available in the application report.

**Delivery Status**

- **Sent:** Meta accepted the request and returned a message ID. This does not independently confirm that the recipient read the message.
- **Not sent:** Required configuration is missing or the delivery failed.
- **Retry:** Failed Business digests can be retried by submitting the data again.

SQLite suppresses repeated accepted Business sends for the same recipient during subsequent runs.

If a request times out, verify delivery in WhatsApp before retrying because Meta may already have received the request.

A live delivery test requires valid credentials, an approved template, and confirmation in the recipient's WhatsApp.

The application supports optional automatic delivery, but it does not require WhatsApp Business credentials for financial analysis and reporting.

---

## 11. Scheduled Operation

The project includes `monitor.py` for scheduled ingestion of financial files from a local inbox.

### Start the Monitor

Open a separate terminal and run:

```bash
python monitor.py
```

The monitor:

1. Loads the root `.env`.
2. Scans the configured `inbox/` directory.
3. Detects new CSV and Excel files.
4. Creates persistent processing jobs.
5. Skips completed files with identical content hashes.

### File Ingestion

Place completed daily financial files into the inbox directory.

For safe ingestion, copy a file using a temporary extension and rename it to its final CSV or XLSX extension once the copy is complete.

The monitor supports:

- One completed daily file per FC.
- A multi-FC financial file.

### Scheduled WhatsApp Notifications

The monitor uses the `monitor_whatsapp_mode` setting in `config.json`.

**Personal mode:**

Open the completed job under Saved jobs, select Manager digests, and open the WhatsApp draft.

**Business mode:**

Configure WhatsApp Business credentials in `.env` and set the monitor mode to `business`.

Keep the monitor running to process incoming files.

The monitor depends on an external process or person depositing the ERP financial extract into the local inbox.

It does not currently generate a missing-file alert when an expected financial file is not received.

---

## 12. Reporting and Dashboard

The application provides two main reporting interfaces.

### Report Section

The report section provides access to:

- Daily P&L calculations.
- Cost percentages.
- Contribution margins.
- Anomaly logs.
- Plain-language insights.
- Manager digest previews.
- Excel report downloads.

The report interface displays up to 50 rows per page.

### Central Dashboard

The dashboard provides a consolidated view of FC performance across reporting dates.

It helps leadership:

- Review daily FC status.
- Identify margin breaches.
- Compare operational performance.
- Track historical performance.
- Identify centres requiring investigation.

The dashboard also supports paginated results.

### Excel Reports

The application generates downloadable Excel reports using OpenPyXL.

The reports provide structured financial results and anomaly information for further analysis.

---

## 13. Application Screenshots

The following screenshots will demonstrate the actual application interface.

### Application Home Page

![Application Home](docs/screenshots/home.png)

### Financial Data Upload

![Financial Upload](docs/screenshots/upload.png)

### Processing Progress

![Processing Progress](docs/screenshots/progress.png)

### Daily P&L Results

![Daily P&L](docs/screenshots/pnl.png)

### Anomaly Detection and Insights

![Anomaly Results](docs/screenshots/anomalies.png)

### Manager Digest

![Manager Digest](docs/screenshots/digest.png)

### Central FC Dashboard

![Central Dashboard](docs/screenshots/dashboard.png)

### Generated Excel Report

![Excel Report](docs/screenshots/report.png)

*Replace the placeholders with screenshots from the running application before publishing.*

---

## 14. Project Structure

```text
case-3/
│
├── app.py
├── engine.py
├── monitor.py
├── learn_baseline.py
│
├── config.json
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   ├── index.html
│   └── dashboard.html
│
├── tests/
│   ├── test_engine.py
│   └── test_web.py
│
├── sample_outputs/
│   ├── report.xlsx
│   └── result.json
│
├── inbox/
│   └── [incoming financial files]
│
├── runtime/
│   └── [SQLite database and generated job files]
│
├── .env
└── .venv/
```

### Important Files

| File | Responsibility |
|---|---|
| `app.py` | Main FastAPI application and web interfaces |
| `engine.py` | Financial analysis, anomaly detection, historical records, notifications and reporting |
| `monitor.py` | Scheduled local inbox monitoring |
| `learn_baseline.py` | Historical baseline calculation |
| `config.json` | Business rules and application configuration |
| `requirements.txt` | Python dependencies |
| `templates/index.html` | Main application interface |
| `templates/dashboard.html` | Central performance dashboard |
| `tests/` | Automated tests |

`.env`, `.venv/`, runtime files, and other private or temporary files should be excluded from version control.

---

## 15. Testing

The project includes automated tests using Pytest.

### Execute Tests

```bash
python -m pytest -q
```

The tests cover financial calculations, anomaly detection, historical processing, web application workflows, and notification behaviour.

WhatsApp delivery request, failure, and retry paths are tested using mocked requests.

A real WhatsApp Business delivery test requires:

- Valid Meta credentials.
- An approved message template.
- An eligible recipient.
- Confirmation in the recipient's WhatsApp.

Mocked tests validate application behaviour but do not establish successful live message delivery.

---

## 16. Known Limitations

The current implementation is designed for local, trusted, single-user evaluation.

Known limitations include:

1. **Single-user deployment:** Authentication and role-based access control are not implemented.

2. **Local Inbox Dependency:** Scheduled monitoring depends on an external system or user depositing completed financial files. There is no automatic missing-file alert.

3. **WhatsApp Personal Delivery:** Personal WhatsApp messages require manual review and sending by the user.

4. **WhatsApp Business Configuration:** Automatic delivery requires valid Meta credentials, recipient eligibility, and an approved template.

5. **Message Length:** Long anomaly explanations may be shortened in WhatsApp Business templates, although full details remain in the report.

6. **Manual Overrides:** Versioned manual business-rule overrides are not implemented.

7. **Historical Baseline Limitations:** Advisory statistical baselines require sufficient historical data and do not replace the deterministic business rules.

8. **Concurrent Processing:** There is no real-time multi-process transaction locking for concurrent monitor and identical manual submissions. Production deployment should use a single ingestion path or a durable central queue.

9. **Cost Causation:** Recommended actions identify potential investigation areas. The system does not independently prove the operational cause of a financial deviation.

10. **External Data Dependency:** The accuracy of financial insights depends on the completeness and correctness of the uploaded ERP financial data.

11. **Production Security:** Encryption, formal retention policies, multi-user permissions, and production-grade deployment controls require further implementation.

---

## 17. What I Would Improve With More Time

The following improvements would make the application more robust and suitable for production deployment.

### Financial Intelligence
- Add actual-versus-budget comparisons.
- Introduce seasonal performance analysis.
- Improve FC-specific historical baselines.
- Add more advanced trend detection.
- Track recurring cost anomalies.

### Human Feedback and Business Rules
- Introduce versioned manual overrides.
- Record approval, reason, and effective date for every override.
- Collect manager feedback on generated recommendations.
- Track whether recommended corrective actions improve future margins.

### Monitoring and Automation
- Add missing-file alerts.
- Integrate directly with ERP systems.
- Improve concurrent background processing.
- Introduce a durable job queue.
- Add automatic retry and recovery mechanisms.

### WhatsApp and Notifications
- Support more notification channels.
- Add delivery monitoring and failure alerts.
- Improve notification templates.
- Support escalation workflows for repeated critical anomalies.

### Production Readiness
- Add authentication and role-based access.
- Implement secure data storage.
- Introduce configurable retention policies.
- Add application monitoring and operational logs.
- Support multi-user access and centralized deployment.

---

## 18. Prozo Assignment Requirements Checklist

The following table maps the Case Study 3 requirements to the application's implementation and documentation.

| Prozo Requirement | Implementation |
|---|---|
| Daily FC financial data ingestion | Implemented |
| CM1 calculation | Implemented |
| CM2 calculation | Implemented |
| CM1 and CM2 percentages | Implemented |
| Individual cost percentages | Implemented |
| Configurable target ranges | Implemented |
| Cost-line anomaly detection | Implemented |
| CM1/CM2 deviation detection | Implemented |
| Red, Yellow, Green and Blue classification | Implemented |
| Plain-language anomaly insights | Implemented |
| Cost contributors ranked by impact | Implemented |
| Recommended investigation actions | Implemented |
| Daily FC manager digest | Implemented |
| WhatsApp personal draft delivery | Implemented |
| WhatsApp Business automatic delivery | Implemented, with external configuration |
| Central FC dashboard | Implemented |
| Historical FC performance | Implemented using SQLite |
| Previous seven records' average CM2 | Implemented |
| Advisory historical baseline learning | Implemented |
| Scheduled local file ingestion | Implemented |

---

## Important Notes

- Financial analysis and report generation work without WhatsApp API credentials.
- Personal WhatsApp drafts do not send automatically.
- Automatic WhatsApp delivery requires Meta Business Platform configuration and may incur message charges.
- Financial calculations use deterministic business rules.
- Historical statistical baselines provide advisory information and do not override required business-rule verdicts.
- The application is intended for trusted local evaluation and should not be exposed directly to the public internet.
