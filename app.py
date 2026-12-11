
from flask import Flask, request, render_template_string
import pandas as pd
import math
import json
from datetime import datetime

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

COLUMNS = ["invoice_id", "customer", "amount", "date", "status"]

DEMO = [
    ["INV001", "Ravi", 5000, "2026-12-08", "Paid"],
    ["INV002", "Kiran", 10000, "2026-12-09", "Paid"],
    ["INV003", "Priya", 3000, "2026-12-10", "Paid"],
    ["INV004", "Arjun", -500, "2026-12-11", "Paid"],
    ["INV001", "Ravi", 5000, "2026-12-08", "Paid"],
    ["INV006", "Meena", 7000, "2026-12-12", "Pending"],
    ["INV007", "", 2500, "2026-12-12", "Paid"],
    ["INV008", "Sita", "invalid", "2026-12-12", "Paid"]
]

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly Revenue Digest</title>
<style>
* {box-sizing:border-box}
body {
    font-family:Arial,sans-serif;
    background:#f1f5f9;
    color:#172033;
    margin:0;
}
header {
    background:#14243d;
    color:white;
    padding:30px;
}
main {max-width:1150px;margin:auto;padding:24px}
.panel {
    background:white;
    padding:22px;
    border-radius:12px;
    margin-bottom:20px;
    box-shadow:0 3px 12px #0000000d;
    overflow:auto;
}
button {
    background:#2563eb;
    color:white;
    border:0;
    padding:12px 18px;
    border-radius:7px;
    cursor:pointer;
    margin:5px;
}
input,select {padding:9px;margin:8px}
.metrics {
    display:grid;
    grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
    gap:15px;
}
.metric {
    background:white;
    padding:20px;
    border-radius:10px;
    border-left:5px solid #2563eb;
}
.metric h2 {color:#2563eb}
table {border-collapse:collapse;width:100%}
td,th {
    border-bottom:1px solid #ddd;
    padding:10px;
    text-align:left;
}
th {background:#e2e8f0}
.success {color:#15803d}
.error {color:#b91c1c}
pre {
    white-space:pre-wrap;
    background:#eef2f7;
    padding:15px;
}
.bar {
    background:#2563eb;
    height:22px;
    border-radius:4px;
    margin-bottom:12px;
}
small {color:#64748b}
</style>
</head>
<body>

<header>
<h1>📊 Weekly Revenue Digest</h1>
<p>Automated Invoice Processing and Revenue Reporting</p>
</header>

<main>

<div class="panel">
<h2>Automation Controls</h2>
<p>Standalone prototype using synthetic invoice data.</p>

<form method="POST" enctype="multipart/form-data">
<label>Input Source:</label>
<select name="mode">
<option value="demo">Demo Data</option>
<option value="upload">Upload CSV</option>
</select>

<input type="file" name="file" accept=".csv">

<br>
<label>Start Date:</label>
<input type="date" name="start" value="{{start}}" required>

<label>End Date:</label>
<input type="date" name="end" value="{{end}}" required>

<br>
<label>
<input type="checkbox" name="failure">
Simulate temporary report failure
</label>

<br>
<button type="submit">▶ Start Weekly Revenue Automation</button>
</form>
</div>

{% if error %}
<div class="panel error">{{error}}</div>
{% endif %}

{% if result %}

<div class="panel success">
Automation completed successfully!
</div>

<div class="metrics">
<div class="metric">
Total Revenue
<h2>₹{{result.revenue}}</h2>
</div>
<div class="metric">
Paid Invoices
<h2>{{result.paid}}</h2>
</div>
<div class="metric">
Pending Invoices
<h2>{{result.pending}}</h2>
</div>
<div class="metric">
Rejected Invoices
<h2>{{result.rejected}}</h2>
</div>
</div>

<div class="panel">
<h2>Customer-wise Revenue</h2>
{% for name, amount in customers.items() %}
<p>{{name}} — ₹{{amount}}</p>
<div class="bar" style="width:{{amount / maximum * 100}}%"></div>
{% endfor %}
</div>

<div class="panel">
<h2>Input Invoices</h2>
{{source_table | safe}}
</div>

<div class="panel">
<h2>Processed Invoices</h2>
{{valid_table | safe}}
</div>

<div class="panel">
<h2>Rejected Invoices</h2>
{{rejected_table | safe}}
</div>

<div class="panel">
<h2>Generated Revenue Report</h2>
<pre>{{report}}</pre>

<button onclick="downloadFile('report')">
Download Revenue Report
</button>

<button onclick="downloadFile('summary')">
Download Summary JSON
</button>

<button onclick="downloadFile('rejected')">
Download Rejected CSV
</button>

<button onclick="downloadFile('processed')">
Download Processed CSV
</button>
</div>

<div class="panel">
<h2>Automation Logs</h2>
<pre>{{logs}}</pre>
<button onclick="downloadFile('logs')">
Download Logs
</button>
</div>

<div class="panel">
<h2>Human Approval Gate</h2>
<label>
<input type="checkbox" id="approval" onchange="approve()">
I have reviewed and approve this report.
</label>
<p id="approvalStatus">Awaiting human approval.</p>
<small>Approval is simulated in this browser.
No external action is performed.</small>
</div>

<script>
const files = {{downloads | tojson}};

function downloadFile(key) {
    const item = files[key];
    const blob = new Blob([item.content], {
        type: item.type
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = item.name;
    a.click();
    URL.revokeObjectURL(url);
}

function approve() {
    const approved =
        document.getElementById("approval").checked;
    document.getElementById("approvalStatus").textContent =
        approved ? "Human approval recorded for this page."
                 : "Awaiting human approval.";
}
</script>

{% endif %}

<p>Weekly Revenue Digest | Python + Pandas + Flask</p>
</main>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():

    context = {
        "result": None,
        "error": None,
        "start": "2026-12-07",
        "end": "2026-12-13"
    }

    if request.method == "GET":
        return render_template_string(HTML, **context)

    logs = []

    def log(message):
        timestamp = datetime.now().isoformat(timespec="seconds")
        logs.append(f"{timestamp} - {message}")

    try:
        log("Automation started")

        start = request.form["start"]
        end = request.form["end"]

        context.update(start=start, end=end)

        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()

        if start_date > end_date:
            raise ValueError("Invalid report date range")

        if request.form.get("mode") == "upload":
            uploaded = request.files.get("file")

            if not uploaded or not uploaded.filename:
                raise ValueError("Please upload a CSV file")

            df = pd.read_csv(uploaded, dtype=str)
        else:
            df = pd.DataFrame(DEMO, columns=COLUMNS)

        missing = [c for c in COLUMNS if c not in df.columns]

        if missing:
            raise ValueError(
                "Missing columns: " + ", ".join(missing)
            )

        valid = []
        rejected = []
        seen = set()
        duplicates = 0

        for _, row in df.iterrows():

            invoice_id = str(row["invoice_id"]).strip()
            customer = str(row["customer"]).strip()
            status = str(row["status"]).strip().upper()
            errors = []

            if not invoice_id or invoice_id.lower() == "nan":
                errors.append("Missing invoice ID")

            if not customer or customer.lower() == "nan":
                errors.append("Missing customer")

            if invoice_id in seen:
                duplicates += 1
                rejected.append({
                    "invoice_id": invoice_id,
                    "customer": customer,
                    "reason": "Duplicate invoice ID"
                })
                continue

            if invoice_id and invoice_id.lower() != "nan":
                seen.add(invoice_id)

            try:
                amount = float(row["amount"])

                if not math.isfinite(amount) or amount <= 0:
                    errors.append("Amount must be positive and finite")

            except (ValueError, TypeError):
                amount = 0
                errors.append("Invalid amount")

            try:
                invoice_date = pd.to_datetime(
                    row["date"], errors="raise"
                ).date()

                if pd.isna(invoice_date):
                    raise ValueError("Missing date")

            except (ValueError, TypeError, OverflowError):
                invoice_date = None
                errors.append("Invalid date")

            if status not in ["PAID", "PENDING"]:
                errors.append("Invalid payment status")

            if errors:
                rejected.append({
                    "invoice_id": invoice_id,
                    "customer": customer,
                    "reason": "; ".join(errors)
                })
            else:
                valid.append({
                    "invoice_id": invoice_id,
                    "customer": customer,
                    "amount": amount,
                    "date": invoice_date,
                    "status": status
                })

        weekly = [
            item for item in valid
            if start_date <= item["date"] <= end_date
        ]

        paid = [
            item for item in weekly
            if item["status"] == "PAID"
        ]

        pending = [
            item for item in weekly
            if item["status"] == "PENDING"
        ]

        revenue = sum(item["amount"] for item in paid)
        average = revenue / len(paid) if paid else 0

        customers = {}

        for item in paid:
            name = item["customer"]
            customers[name] = (
                customers.get(name, 0) + item["amount"]
            )

        log(f"Validated {len(df)} invoices")
        log(f"Rejected invoices: {len(rejected)}")
        log(f"Duplicate invoices: {duplicates}")

        summary = {
            "period": f"{start} to {end}",
            "total_invoices": len(df),
            "valid_invoices": len(weekly),
            "paid_invoices": len(paid),
            "pending_invoices": len(pending),
            "rejected_invoices": len(rejected),
            "duplicate_invoices": duplicates,
            "total_revenue": revenue,
            "average_invoice": average,
            "customer_revenue": customers
        }

        report = (
            "WEEKLY REVENUE DIGEST\n"
            "========================\n"
            f"Period: {start} to {end}\n"
            f"Total invoices: {len(df)}\n"
            f"Valid invoices in period: {len(weekly)}\n"
            f"Paid invoices: {len(paid)}\n"
            f"Pending invoices: {len(pending)}\n"
            f"Rejected invoices: {len(rejected)}\n"
            f"Duplicate invoices: {duplicates}\n"
            f"Total revenue: Rs. {revenue:,.2f}\n"
            f"Average invoice: Rs. {average:,.2f}\n"
            "\nCUSTOMER REVENUE\n"
        )

        for name, amount in customers.items():
            report += f"{name}: Rs. {amount:,.2f}\n"

        report += "\nREJECTED INVOICES\n"

        for item in rejected:
            report += (
                f"{item['invoice_id']}: "
                f"{item['reason']}\n"
            )

        success = False

        for attempt in range(1, 4):
            try:
                if request.form.get("failure") and attempt == 1:
                    raise ConnectionError(
                        "Simulated temporary failure"
                    )

                report_output = report.encode("utf-8").decode("utf-8")
                log(f"Report generated on attempt {attempt}")
                success = True
                break

            except Exception as error:
                log(f"Attempt {attempt} failed: {error}")

        if not success:
            raise RuntimeError("Report generation failed after retries")

        log("Automation completed successfully")

        valid_df = pd.DataFrame(weekly, columns=COLUMNS)

        rejected_df = pd.DataFrame(
            rejected,
            columns=["invoice_id", "customer", "reason"]
        )

        downloads = {
            "report": {
                "name": "revenue_report.txt",
                "type": "text/plain",
                "content": report_output
            },
            "summary": {
                "name": "revenue_summary.json",
                "type": "application/json",
                "content": json.dumps(summary, indent=4)
            },
            "rejected": {
                "name": "rejected_invoices.csv",
                "type": "text/csv",
                "content": rejected_df.to_csv(index=False)
            },
            "processed": {
                "name": "processed_invoices.csv",
                "type": "text/csv",
                "content": valid_df.to_csv(index=False)
            },
            "logs": {
                "name": "automation.log",
                "type": "text/plain",
                "content": "\n".join(logs)
            }
        }

        context.update(
            result={
                "revenue": f"{revenue:,.2f}",
                "paid": len(paid),
                "pending": len(pending),
                "rejected": len(rejected)
            },
            customers=customers,
            maximum=max(customers.values(), default=1),
            source_table=df.to_html(index=False),
            valid_table=valid_df.to_html(index=False),
            rejected_table=rejected_df.to_html(index=False),
            report=report_output,
            logs="\n".join(logs),
            downloads=downloads
        )

    except Exception as error:
        context["error"] = str(error)

    return render_template_string(HTML, **context)


if __name__ == "__main__":
    app.run()
