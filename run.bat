@echo off
echo Libraries install ho rahi hain, thoda intezar karein...
pip install -r requirements.txt
echo Smart Vegetable Tracker shuru ho raha hai...
start http://localhost:5000
python app.py
pause
