
import subprocess, socket, sqlite3, time, re, os, threading, webbrowser
from datetime import datetime
from flask import Flask, jsonify

DB = os.path.join(os.path.expanduser("~"), "weather.db")
NOWIN = 0x08000000

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, creationflags=NOWIN).stdout

def find_router():
    lines = run(["ipconfig"]).splitlines()
    for i, l in enumerate(lines):
        if "Gateway" in l or "Passerelle" in l:
            for x in lines[i:i + 2]:
                m = re.search(r"(\d+\.\d+\.\d+\.\d+)", x)
                if m:
                    return m.group(1)
    return None

def ping_ms(host):
    if not host:
        return None
    m = re.search(r"(?:Average|Moyenne)\s*=\s*(\d+)\s*ms", run(["ping", "-n", "3", host]))
    return int(m.group(1)) if m else None

def dns_ms(name="google.com"):
    t = time.time()
    try:
        socket.gethostbyname(name)
        return int((time.time() - t) * 1000)
    except OSError:
        return None

def wifi_signal():
    m = re.search(r"Signal\s*:\s*(\d+)%", run(["netsh", "wlan", "show", "interfaces"]))
    return int(m.group(1)) if m else None

def collector():
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS m (ts TEXT, router INT, internet INT, dns INT, signal INT)")
    while True:
        router = find_router()
        row = (datetime.now().isoformat(timespec="seconds"), ping_ms(router), ping_ms("8.8.8.8"), dns_ms(), wifi_signal())
        db.execute("INSERT INTO m VALUES (?,?,?,?,?)", row)
        db.commit()
        time.sleep(30)

app = Flask("app")

PAGE = """
<html><body style="font-family:sans-serif;max-width:800px;margin:auto">
<h2>Network Weather</h2>
<canvas id="c"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
function load() {
fetch('/data').then(r => r.json()).then(d => {
  const net = d.map(x => x.internet).filter(v => v !== null);
  const m = net.reduce((a, b) => a + b, 0) / (net.length || 1);
  const sd = Math.sqrt(net.reduce((a, b) => a + (b - m) ** 2, 0) / (net.length || 1));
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
}
load();
</script></body></html>
"""

@app.route("/")
def home():
    return PAGE

@app.route("/data")
def data():
    db = sqlite3.connect(DB)
    rows = db.execute("SELECT ts, router, internet, dns, signal FROM m ORDER BY ts DESC LIMIT 200").fetchall()
    return jsonify([dict(ts=r[0], router=r[1], internet=r[2], dns=r[3], signal=r[4]) for r in reversed(rows)])

threading.Thread(target=collector, daemon=True).start()
threading.Timer(2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
app.run(port=5000)