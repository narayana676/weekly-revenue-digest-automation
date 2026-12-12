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
