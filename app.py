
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
:root{--navy:#10233f;--blue:#2563eb;--ink:#172b46;--muted:#64748b;--line:#e2e8f0}*{box-sizing:border-box}body{margin:0;background:#f1f5f9;color:var(--ink);font:15px/1.6 system-ui,-apple-system,Segoe UI,sans-serif}header{background:linear-gradient(120deg,#10233f,#234c80);color:white;padding:34px max(24px,calc((100% - 1160px)/2));border-bottom:4px solid #60a5fa}header h1{font-size:clamp(24px,4vw,36px);margin:8px 0}header p{color:#cbdcf2;margin:0}.eyebrow{font-size:11px;letter-spacing:2px;font-weight:700;color:#a8c9ff}main{max-width:1208px;margin:auto;padding:28px 24px}.panel{background:white;border:1px solid var(--line);border-radius:18px;padding:24px;margin-bottom:22px;box-shadow:0 4px 18px #10233f08;overflow:auto}h2{font-size:20px;margin:0 0 12px}p{margin:8px 0 16px}.muted,small{color:var(--muted)}.formgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.field{display:flex;flex-direction:column;gap:7px;font-weight:600}.field input,.field select{width:100%;min-width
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
