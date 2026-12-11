
import streamlit as st
import pandas as pd
import json
import logging
from pathlib import Path
from datetime import date

st.set_page_config(
    page_title="Weekly Revenue Digest",
    page_icon="📊",
    layout="wide"
)

# ---------------- CONFIGURATION ----------------

OUTPUT = Path("output")
LOGS = Path("logs")

OUTPUT.mkdir(exist_ok=True)
LOGS.mkdir(exist_ok=True)

logging.basicConfig(
    filename=str(LOGS / "automation.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    force=True
)

logger = logging.getLogger("RevenueDigest")

REQUIRED = [
    "invoice_id", "customer", "amount", "date", "status"
]

# ---------------- HEADER ----------------

st.title("📊 Weekly Revenue Digest")
st.caption("Automated Invoice Processing and Revenue Reporting")

st.info(
    "Standalone prototype using synthetic invoice data. "
    "No external company integration is connected."
)

# ---------------- SIDEBAR ----------------

st.sidebar.title("Automation Controls")

mode = st.sidebar.radio(
    "Select Input",
    ["Demo Data", "Upload CSV"]
)

start_date = st.sidebar.date_input(
    "Report Start Date",
    value=date(2026, 12, 7)
)

end_date = st.sidebar.date_input(
    "Report End Date",
    value=date(2026, 12, 13)
)

if start_date > end_date:
    st.error("Start date cannot be after end date.")
    st.stop()

simulate_failure = st.sidebar.checkbox(
    "Simulate temporary report failure"
)

# ---------------- INPUT DATA ----------------

demo_data = [
    ["INV001", "Ravi", 5000, "2026-12-08", "Paid"],
    ["INV002", "Kiran", 10000, "2026-12-09", "Paid"],
    ["INV003", "Priya", 3000, "2026-12-10", "Paid"],
    ["INV004", "Arjun", -500, "2026-12-11", "Paid"],
    ["INV001", "Ravi", 5000, "2026-12-08", "Paid"],
    ["INV006", "Meena", 7000, "2026-12-12", "Pending"],
    ["INV007", "", 2500, "2026-12-12", "Paid"],
    ["INV008", "Sita", "invalid", "2026-12-12", "Paid"]
]

if mode == "Demo Data":
    df = pd.DataFrame(demo_data, columns=REQUIRED)
    st.subheader("Synthetic Invoice Dataset")
    st.dataframe(df, use_container_width=True)

else:
    uploaded = st.file_uploader(
        "Upload your invoice CSV",
        type=["csv"]
    )

    if uploaded is None:
        st.warning("Upload a CSV file to continue.")
        st.stop()

    try:
        df = pd.read_csv(uploaded)
    except Exception as error:
        st.error(f"Unable to read CSV: {error}")
        st.stop()

    st.subheader("Uploaded Invoice Dataset")
    st.dataframe(df, use_container_width=True)

# ---------------- VALIDATION ----------------

def validate_invoices(data):

    missing = [col for col in REQUIRED if col not in data.columns]

    if missing:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing)
        )

    valid = []
    rejected = []
    seen = set()
    duplicates = []

    for _, row in data.iterrows():

        invoice_id = str(row["invoice_id"]).strip()
        customer = str(row["customer"]).strip()
        errors = []

        if not invoice_id or invoice_id.lower() == "nan":
            errors.append("Missing invoice ID")

        if not customer or customer.lower() == "nan":
            errors.append("Missing customer name")

        if invoice_id and invoice_id.lower() != "nan":
            if invoice_id in seen:
                duplicates.append(invoice_id)
                rejected.append({
                    "invoice_id": invoice_id,
                    "customer": customer,
                    "reason": "Duplicate invoice ID"
                })
                continue

            seen.add(invoice_id)

        try:
            amount = float(row["amount"])
            if amount <= 0:
                errors.append("Amount must be positive")
        except (ValueError, TypeError):
            amount = 0
            errors.append("Invalid amount")

        try:
            invoice_date = pd.to_datetime(
                row["date"], errors="raise"
            ).date()
        except (ValueError, TypeError):
            invoice_date = None
            errors.append("Invalid date")

        status = str(row["status"]).strip().upper()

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

    return valid, rejected, duplicates


# ---------------- AUTOMATION TRIGGER ----------------

st.divider()

st.subheader("⚙️ Run Automation")

if st.button("▶ Start Weekly Revenue Automation",
             type="primary",
             use_container_width=True):

    try:
        logger.info("Automation started")

        valid, rejected, duplicates = validate_invoices(df)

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

        customer_revenue = {}

        for item in paid:
            customer = item["customer"]
            customer_revenue[customer] = (
                customer_revenue.get(customer, 0)
                + item["amount"]
            )

        # ---------------- RETRY LOGIC ----------------

        report_text = (
            "WEEKLY REVENUE DIGEST\n"
            "========================\n"
            f"Period: {start_date} to {end_date}\n"
            f"Total invoices: {len(df)}\n"
            f"Valid invoices in period: {len(weekly)}\n"
            f"Paid invoices: {len(paid)}\n"
            f"Pending invoices: {len(pending)}\n"
            f"Rejected invoices: {len(rejected)}\n"
            f"Duplicate invoices: {len(duplicates)}\n"
            f"Total revenue: Rs. {revenue:,.2f}\n"
            f"Average invoice: Rs. {average:,.2f}\n"
            "\nCUSTOMER REVENUE\n"
            + "\n".join(
                f"{name}: Rs. {amount:,.2f}"
                for name, amount in customer_revenue.items()
            )
            + "\n\nREJECTED INVOICES\n"
            + "\n".join(
                f"{item['invoice_id']}: {item['reason']}"
                for item in rejected
            )
        )

        success = False

        for attempt in range(1, 4):
            try:
                if simulate_failure and attempt == 1:
                    raise ConnectionError(
                        "Simulated temporary failure"
                    )

                (OUTPUT / "revenue_report.txt").write_text(
                    report_text, encoding="utf-8"
                )

                success = True
                logger.info("Report generated on attempt %s", attempt)
                break

            except Exception as error:
                logger.warning(
                    "Attempt %s failed: %s", attempt, error
                )

        if not success:
            raise RuntimeError("Report generation failed after retries")

        # ---------------- SAVE OUTPUTS ----------------

        pd.DataFrame(weekly).to_csv(
            OUTPUT / "processed_invoices.csv", index=False
        )

        pd.DataFrame(
            rejected,
            columns=["invoice_id", "customer", "reason"]
        ).to_csv(
            OUTPUT / "rejected_invoices.csv", index=False
        )

        summary = {
            "total_invoices": len(df),
            "valid_invoices": len(weekly),
            "paid_invoices": len(paid),
            "pending_invoices": len(pending),
            "rejected_invoices": len(rejected),
            "duplicate_invoices": len(duplicates),
            "total_revenue": revenue,
            "average_invoice": average,
            "customer_revenue": customer_revenue
        }

        with open(OUTPUT / "revenue_summary.json", "w") as file:
            json.dump(summary, file, indent=4)

        # ---------------- DASHBOARD ----------------

        st.success("Automation completed successfully!")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Revenue", f"₹{revenue:,.2f}")
        col2.metric("Paid Invoices", len(paid))
        col3.metric("Pending Invoices", len(pending))
        col4.metric("Rejected Invoices", len(rejected))

        st.subheader("Customer-wise Revenue")

        if customer_revenue:
            chart = pd.DataFrame(
                list(customer_revenue.items()),
                columns=["Customer", "Revenue"]
            ).set_index("Customer")

            st.bar_chart(chart)

        st.subheader("Processed Invoices")
        st.dataframe(
            pd.DataFrame(weekly),
            use_container_width=True
        )

        st.subheader("Rejected Invoices")
        st.dataframe(
            pd.DataFrame(rejected),
            use_container_width=True
        )

        st.subheader("Generated Revenue Report")

        st.text(report_text)

        st.download_button(
            "⬇ Download Revenue Report",
            report_text,
            file_name="revenue_report.txt"
        )

        st.download_button(
            "⬇ Download Revenue Summary JSON",
            json.dumps(summary, indent=4),
            file_name="revenue_summary.json"
        )

        st.download_button(
            "⬇ Download Rejected Invoices CSV",
            pd.DataFrame(rejected).to_csv(index=False),
            file_name="rejected_invoices.csv"
        )

        # ---------------- HUMAN APPROVAL ----------------

        st.divider()
        st.subheader("Human Approval Gate")

        st.warning(
            "Report is ready. No external action will be performed."
        )

        approved = st.checkbox(
            "I have reviewed and approve this report."
        )

        if approved:
            st.success("Human approval recorded.")
            logger.info("Human approval recorded")
        else:
            st.info("Awaiting human approval.")

        st.caption(
            "Approval is recorded only in this app session. "
            "No external action or company integration is connected."
        )

    except Exception as error:
        logger.exception("Automation failed")
        st.error(f"Automation failed: {error}")

st.divider()
st.caption("Weekly Revenue Digest | Python + Pandas + Streamlit")
