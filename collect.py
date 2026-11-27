
import subprocess, socket, sqlite3, time, re
from datetime import datetime
ROUTER = "192.168.1.254"  
def ping_ms(host):
    r = subprocess.run(["ping", "-n", "3", host], capture_output=True, text=True)
    m = re.search(r"(?:Average|Moyenne)\s*=\s*(\d+)\s*ms", r.stdout)
    return int(m.group(1)) if m else None

def dns_ms(name="google.com"):
    t = time.time()
    try:
        socket.gethostbyname(name)
        return int((time.time() - t) * 1000)
    except OSError:
        return None

def wifi_signal():
    r = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True)
    m = re.search(r"Signal\s*:\s*(\d+)%", r.stdout)
    return int(m.group(1)) if m else None

db = sqlite3.connect("weather.db")
db.execute("CREATE TABLE IF NOT EXISTS m (ts TEXT, router INT, internet INT, dns INT, signal INT)")

while True:
    row = (datetime.now().isoformat(timespec="seconds"), ping_ms(ROUTER), ping_ms("8.8.8.8"), dns_ms(), wifi_signal())
    db.execute("INSERT INTO m VALUES (?,?,?,?,?)", row)
    db.commit()
    print(row)
    time.sleep(30)
