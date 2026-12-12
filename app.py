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
:root{--navy:#10233f;--blue:#2563eb;--ink:#172b46;--muted:#64748b;--line:#e2e8f0}
*{box-sizing:border-box}
body{margin:0;background:#f1f5f9;color:var(--ink);font:15px/1.6 system-ui,-apple-system,Segoe UI,sans-serif}
header{background:linear-gradient(120deg,#10233f,#234c80);color:white;padding:34px max(24px,calc((100% - 1160px)/2));border-bottom:4px solid #60a5fa}
header h1{font-size:clamp(24px,4vw,36px);margin:8px 0}
header p{color:#cbdcf2;margin:0}
.eyebrow{font-size:11px;letter-spacing:2px;font-weight:700;color:#a8c9ff}
main{max-width:1208px;margin:auto;padding:28px 24px}
.panel{background:white;border:1px solid var(--line);border-radius:18px;padding:24px;margin-bottom:22px;box-shadow:0 4px 18px #10233f08;overflow:auto}
h2{font-size:20px;margin:0 0 12px}
p{margin:8px 0 16px}
.muted,small{color:var(--muted)}
.formgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.field{display:flex;flex-direction:column;gap:7px;font-weight:600}
.field input,.field select{width:100%;min-width:0;border:1px solid #cbd5e1;border-radius:9px;background:#fff;color:var(--ink);padding:12px;font:inherit}
.upload{border:2px dashed #b5c9e7;border-radius:12px;background:#f8faff;padding:16px;margin:18px 0}
.upload input{max-width:100%}
.upload[hidden]{display:none}
.retry{display:flex;gap:12px;align-items:center;background:#f1f5f9;border-radius:12px;padding:15px;margin:20px 0}
.retry input,#approval{accent-color:var(--blue);width:18px;height:18px;flex-shrink:0}
button{background:var(--blue);color:white;border:0;padding:12px 18px;border-radius:9px;cursor:pointer;margin:4px 6px 4px 0;font:600 14px system-ui;transition:background .15s}
button:hover{background:#1d4ed8}
button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #93c5fd;outline-offset:3px}
.run{width:100%;margin:0;padding:15px}
.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:22px}
.metric{background:white;border:1px solid var(--line);border-top:4px solid var(--blue);padding:20px;border-radius:14px;color:var(--muted);font-weight:600}
.metric h2{font-size:clamp(20px,2.4vw,30px);margin:8px 0 0;color:var(--blue);overflow-wrap:anywhere}
.metric:nth-child(2){border-top-color:#16a34a}
.metric:nth-child(2) h2{color:#15803d}
.metric:nth-child(3){border-top-color:#d97706}
.metric:nth-child(3) h2{color:#b45309}
.metric:nth-child(4){border-top-color:#dc2626}
.metric:nth-child(4) h2{color:#b91c1c}
table{border-collapse:collapse;width:100%;font-size:14px}
td,th{border-bottom:1px solid var(--line);padding:12px;text-align:left}
th{background:#edf3fb;color:#334155;white-space:nowrap}
tr:nth-child(even){background:#f8fafc}
.success{color:#166534;background:#ecfdf5;border-color:#bbf7d0}
.error{color:#991b1b;background:#fef2f2;border-color:#fecaca}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#10233f;color:#e2e8f0;padding:20px;border-radius:12px;font-size:13px}
.bar{background:linear-gradient(90deg,#2563eb,#60a5fa);height:16px;border-radius:20px;margin-bottom:18px}
.track{background:#eaf0f8;border-radius:20px}
.chartlabel{display:flex;justify-content:space-between;gap:12px;margin:12px 0 6px}
.footer{text-align:center;color:var(--muted);font-size:13px;padding:12px}
.approval{display:flex;align-items:center;gap:10px}
@media(max-width:750px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}
.panel{padding:18px}
main{padding:18px 12px}
}
@media(max-width:480px){.formgrid{grid-template-columns:1fr}
.metric{padding:12px}
}

</style>
</head>
<body>

<header>
<div class="eyebrow">FINANCE WORKSPACE / REVENUE ANALYTICS</div><h1>Weekly Revenue Digest</h1>
<p>Automated Invoice Processing and Revenue Reporting</p>
</header>

<main>

<div class="panel">
<h2>Automation workspace</h2>
<p class="muted">Select a dataset and reporting period to generate your revenue digest. Use synthetic data only.</p>
<form method="POST" enctype="multipart/form-data">
<div class="field"><label for="mode">Data source</label><select id="mode" name="mode" onchange="syncUpload()"><option value="demo" {% if request.form.get('mode','demo') == 'demo' %}selected{% endif %}>Demo dataset</option><option value="upload" {% if request.form.get('mode') == 'upload' %}selected{% endif %}>Upload CSV</option></select></div>
<div class="upload" id="uploadBox"><label for="csv"><strong>Upload invoice dataset</strong></label><p class="muted">CSV format · Maximum request size 2 MB · Select the file again for each run.</p><input id="csv" type="file" name="file" accept=".csv,text/csv"></div>
<div class="formgrid"><div class="field"><label for="start">Start date</label><input id="start" type="date" name="start" value="{{start}}" required></div><div class="field"><label for="end">End date</label><input id="end" type="date" name="end" value="{{end}}" required></div></div>
<label class="retry"><input type="checkbox" name="failure" {% if request.form.get('failure') %}checked{% endif %}><span><strong>Simulate temporary report failure</strong><br><small>Test automatic retry and recovery.</small></span></label>
<button class="run" type="submit">▶ Run revenue automation</button>
</form>
<script>function syncUpload(){const upload=document.getElementById('mode').value==='upload';document.getElementById('uploadBox').hidden=!upload;document.getElementById('csv').required=upload;}syncUpload();</script>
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
<div class="chartlabel"><strong>{{name}}</strong><span>₹{{ "{:,.2f}".format(amount) }}</span></div>
<div class="track"><div class="bar" style="width:{{amount / maximum * 100}}%"></div></div>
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
<label class="approval">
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

<p class="footer">Weekly Revenue Digest · Python + Pandas + Flask · Prototype</p>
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
