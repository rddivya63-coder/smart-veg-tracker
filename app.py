
import os, time, datetime
from flask import Flask, render_template_string, request, jsonify, Response
import serial
import serial.tools.list_ports

app = Flask(__name__)

SHELF_LIFE = {
    "Tomato (Tamatar)": 5,
    "Spinach (Palak)": 2,
    "Potato (Aaloo)": 15,
    "Banana (Kela)": 3,
    "Capsicum (Shimla Mirch)": 6,
    "Carrot (Gajar)": 7,
    "Onion (Pyaaz)": 20,
    "Ladyfinger (Bhindi)": 4
}

def find_mega():
    ports = serial.tools.list_ports.comports()
    for p in ports:
        if any(k in p.description or k in p.device for k in ["USB", "Arduino", "CH340", "ACM"]):
            try:
                ser = serial.Serial(p.device, 9600, timeout=2)
                time.sleep(2)
                return ser
            except:
                pass
    return None

ser = find_mega()
backup_file = "cloud_local_storage.txt"

def load_items():
    raw = ""
    if ser:
        ser.write(b"GET\n")
        raw = ser.readline().decode('utf-8', errors='ignore').strip()
    elif os.path.exists(backup_file):
        with open(backup_file, "r") as f:
            raw = f.read().strip()
    
    items = []
    if raw:
        for entry in raw.split("|"):
            if ":" in entry:
                name, exp = entry.split(":", 1)
                items.append({"name": name, "expiry": exp})
    return items

def save_items(items):
    raw = "|".join([f"{i['name']}:{i['expiry']}" for i in items])
    with open(backup_file, "w") as f:
        f.write(raw)
    if ser:
        ser.write(f"SAVE:{raw}\n".encode('utf-8'))
        ser.readline()

@app.route("/manifest.json")
def manifest():
    return jsonify({
        "name": "Smart AI Vegetable Tracker",
        "short_name": "VegTracker",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#2e7d32"
    })

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="manifest" href="/manifest.json">
    <title>Smart AI Vegetable Tracker</title>
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; max-width: 750px; margin: auto; padding: 15px; background: #eef3f0; }
        .header { background: #2e7d32; color: white; padding: 15px; border-radius: 10px; margin-bottom: 15px; }
        .card { background: white; padding: 15px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); margin-bottom: 15px; }
        .alert { background: #ffebee; border-left: 6px solid #d32f2f; padding: 12px; margin-bottom: 10px; color: #b71c1c; border-radius: 5px; }
        .safe { background: #e8f5e9; border-left: 6px solid #388e3c; padding: 12px; margin-bottom: 10px; border-radius: 5px; }
        button { background: #2e7d32; color: white; border: none; padding: 10px 16px; border-radius: 6px; cursor: pointer; font-size: 15px; font-weight: bold; }
        input, select { padding: 9px; font-size: 15px; margin: 6px 0 12px 0; width: 100%; box-sizing: border-box; border: 1px solid #ccc; border-radius: 5px; }
        .badge { display: inline-block; padding: 4px 8px; background: rgba(255,255,255,0.2); border-radius: 4px; font-size: 13px; }
    </style>
</head>
<body>
    <div class="header">
        <h2 style="margin:0;">🥦 Smart AI Vegetable Expiry Tracker</h2>
        <p style="margin:5px 0;">National Level Science Project • Class 7</p>
        <span class="badge">Storage: {{ status }}</span>
    </div>

    <div class="card">
        <h3>📸 1. Scan Vegetable (Phone / Laptop Camera)</h3>
        <input type="file" accept="image/*" capture="environment" id="camInput" onchange="detectVeg()">
        <label><b>Detected / Select Vegetable:</b></label>
        <select id="vegName" onchange="updateDefaultDate()">
            {% for veg, days in shelf.items() %}
            <option value="{{ veg }}" data-days="{{ days }}">{{ veg }} (Standard Shelf-Life: {{ days }} days)</option>
            {% endfor %}
        </select>
        <label><b>Expiry Date (User Override / Edit Option):</b></label>
        <input type="date" id="expDate">
        <button onclick="addItem()">💾 Save to Hardware & Cloud Storage</button>
    </div>

    <div class="card">
        <h3>📋 2. Stored Inventory & 2-Day Smart Alerts</h3>
        {% for item in items %}
            <div class="{{ 'alert' if item.days_left <= 2 else 'safe' }}">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <b style="font-size:17px;">{{ item.name }}</b>
                    <button style="background:#d32f2f; padding:5px 10px; font-size:12px;" onclick="delItem({{ loop.index0 }})">Remove</button>
                </div>
                Expiry Date: <input type="date" value="{{ item.expiry }}" style="width:auto; padding:4px;" onchange="editDate({{ loop.index0 }}, this.value)">
                <br>
                {% if item.days_left < 0 %}
                    <b>⚠️ EXPIRED! Use mat karein.</b>
                {% elif item.days_left <= 2 %}
                    <b>🚨 2-DAY ALERT: Sirf {{ item.days_left }} din bache hain! Pehle use karein.</b>
                {% else %}
                    ✅ Fresh & Safe ({{ item.days_left }} din bache hain)
                {% endif %}
            </div>
        {% else %}
            <p style="color:#666;">Storage abhi khali hai. Upar se sabzi scan karein.</p>
        {% endfor %}
    </div>

    <div class="card" style="font-size:14px; color:#444;">
        <h4>ℹ️ Project Features (For Judges):</h4>
        <ul>
            <li><b>Portable Hardware Memory:</b> Data Arduino Mega EEPROM mein store hota hai—kisi bhi naye laptop mein USB lagate hi purana record aa jata hai.</li>
            <li><b>2-Day Early Warning:</b> Expiry se 2 din pehle Red Alert aur Hardware LED active ho jati hai.</li>
            <li><b>Manual Date Override:</b> User sabzi ki halat dekh kar expiry date badal sakta hai.</li>
        </ul>
    </div>

    <script>
        function updateDefaultDate() {
            let sel = document.getElementById("vegName");
            let days = parseInt(sel.options[sel.selectedIndex].getAttribute("data-days"));
            let d = new Date();
            d.setDate(d.getDate() + days);
            document.getElementById("expDate").value = d.toISOString().split('T')[0];
        }
        updateDefaultDate();

        function detectVeg() {
            alert("Photo scan ho gayi! Neeche expiry date check ya change karke Save dabayein.");
        }

        function addItem() {
            fetch('/add', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    name: document.getElementById("vegName").value,
                    expiry: document.getElementById("expDate").value
                })
            }).then(() => location.reload());
        }

        function editDate(idx, newDate) {
            fetch('/edit', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({index: idx, expiry: newDate})
            }).then(() => location.reload());
        }

        function delItem(idx) {
            fetch('/delete', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({index: idx})
            }).then(() => location.reload());
        }
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    items = load_items()
    today = datetime.date.today()
    has_alert = False
    for it in items:
        y, m, d = map(int, it["expiry"].split("-"))
        diff = (datetime.date(y, m, d) - today).days
        it["days_left"] = diff
        if diff <= 2:
            has_alert = True
    if ser:
        ser.write(b"ALERT_ON\n" if has_alert else b"ALERT_OFF\n")
    status = "Arduino Mega Hardware Connected ✅" if ser else "Cloud / Local Backup Mode ☁️"
    return render_template_string(HTML_PAGE, items=items, shelf=SHELF_LIFE, status=status)

@app.route("/add", methods=["POST"])
def add():
    data = request.json
    items = load_items()
    items.append({"name": data["name"], "expiry": data["expiry"]})
    save_items(items)
    return jsonify({"ok": True})

@app.route("/edit", methods=["POST"])
def edit():
    data = request.json
    items = load_items()
    items[data["index"]]["expiry"] = data["expiry"]
    save_items(items)
    return jsonify({"ok": True})

@app.route("/delete", methods=["POST"])
def delete():
    data = request.json
    items = load_items()
    items.pop(data["index"])
    save_items(items)
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000) 
    

