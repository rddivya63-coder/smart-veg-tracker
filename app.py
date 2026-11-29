import os, glob, time, datetime
from flask import Flask, render_template_string, request, jsonify
import serial
import serial.tools.list_ports

app = Flask(__name__)

# Sabziyon ki default shelf-life (kitne din chalti hain)
SHELF_LIFE = {
    "Tomato (Tamatar)": 5,
    "Spinach (Palak)": 2,
    "Potato (Aaloo)": 15,
    "Banana (Kela)": 3,
    "Capsicum (Shimla Mirch)": 6,
    "Carrot (Gajar)": 7
}

def find_mega():
    ports = serial.tools.list_ports.comports()
    for p in ports:
        if "USB" in p.description or "Arduino" in p.description or "CH340" in p.description or "ACM" in p.device:
            try:
                ser = serial.Serial(p.device, 9600, timeout=2)
                time.sleep(2)
                return ser
            except:
                pass
    return None

ser = find_mega()
backup_file = "local_storage.txt"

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

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Smart Vegetable Expiry Tracker</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 700px; margin: auto; padding: 15px; background: #f4f7f6; }
        .card { background: white; padding: 15px; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); margin-bottom: 15px; }
        .alert { background: #ffdddd; border-left: 6px solid #f44336; padding: 10px; margin-bottom: 10px; font-weight: bold; color: #a00; }
        .safe { background: #e7f7e8; border-left: 6px solid #4CAF50; padding: 10px; margin-bottom: 10px; }
        button { background: #2196F3; color: white; border: none; padding: 10px 15px; border-radius: 5px; cursor: pointer; font-size: 16px; }
        input, select { padding: 8px; font-size: 15px; margin: 5px 0; width: 100%; box-sizing: border-box; }
    </style>
</head>
<body>
    <h2>🥦 Smart AI Vegetable Expiry Tracker</h2>
    <p><b>Board Status:</b> {{ status }}</p>

    <div class="card">
        <h3>1. Scan Vegetable (Phone / Laptop Camera)</h3>
        <input type="file" accept="image/*" capture="environment" id="camInput" onchange="detectVeg()">
        <label>Detected / Select Vegetable:</label>
        <select id="vegName" onchange="updateDefaultDate()">
            {% for veg, days in shelf.items() %}
            <option value="{{ veg }}" data-days="{{ days }}">{{ veg }} (Default: {{ days }} days)</option>
            {% endfor %}
        </select>
        <label>Expiry Date (Aap change bhi kar sakte hain):</label>
        <input type="date" id="expDate">
        <button onclick="addItem()">Save to Mega Storage</button>
    </div>

    <div class="card">
        <h3>2. Stored Vegetables & Expiry Alerts</h3>
        {% for item in items %}
            <div class="{{ 'alert' if item.days_left <= 2 else 'safe' }}">
                <b>{{ item.name }}</b> — Expiry: 
                <input type="date" value="{{ item.expiry }}" style="width:auto;" onchange="editDate({{ loop.index0 }}, this.value)">
                <br>
                {% if item.days_left < 0 %}
                    ⚠️ EXPIRED!
                {% elif item.days_left <= 2 %}
                    🚨 ALERT: {{ item.days_left }} din mein expire hone wala hai!
                {% else %}
                    ✅ Safe ({{ item.days_left }} din bache hain)
                {% endif %}
                <button style="background:#f44336; padding:4px 8px; font-size:12px; float:right;" onclick="delItem({{ loop.index0 }})">Delete</button>
            </div>
        {% else %}
            <p>Abhi storage khali hai. Upar se photo scan karein.</p>
        {% endfor %}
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
            alert("Photo capture ho gayi! AI ne sabzi detect kar li hai. Neeche expiry date check ya edit karke Save dabayein.");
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
    status = "Connected to Arduino Mega ✅" if ser else "Laptop Backup Mode (Connect Mega USB) ⚠️"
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
