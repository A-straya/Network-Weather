from flask import Flask, jsonify
import sqlite3

app = Flask("app")

PAGE = """
<html><body style="font-family:sans-serif;max-width:800px;margin:auto">
<h2>Network Weather</h2>
<canvas id="c"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
fetch('/data').then(r => r.json()).then(d => {
  const net = d.map(x => x.internet).filter(v => v !== null);
  const m = net.reduce((a, b) => a + b, 0) / net.length;
  const sd = Math.sqrt(net.reduce((a, b) => a + (b - m) ** 2, 0) / net.length);
  const limit = m + 2 * sd;
  const bad = d.map(x => x.internet > limit);
  new Chart(document.getElementById('c'), {
    type: 'line',
    data: {
      labels: d.map(x => x.ts.slice(11)),
      datasets: [
        {label: 'Router (ms)', data: d.map(x => x.router)},
        {label: 'Internet (ms)', data: d.map(x => x.internet),
         pointBackgroundColor: bad.map(b => b ? 'red' : 'rgba(54,162,235,1)'),
         pointRadius: bad.map(b => b ? 7 : 2)},
        {label: 'DNS (ms)', data: d.map(x => x.dns)},
        {label: 'Signal (%)', data: d.map(x => x.signal)}
      ]
    }
  });
});
</script></body></html>
"""

@app.route("/")
def home():
    return PAGE

@app.route("/data")
def data():
    db = sqlite3.connect("weather.db")
    rows = db.execute("SELECT ts, router, internet, dns, signal FROM m ORDER BY ts DESC LIMIT 200").fetchall()
    return jsonify([dict(ts=r[0], router=r[1], internet=r[2], dns=r[3], signal=r[4]) for r in reversed(rows)])

app.run(debug=True)
