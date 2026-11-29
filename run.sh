#!/bin/bash
echo "Libraries install ho rahi hain..."
pip3 install -r requirements.txt
echo "Smart Vegetable Tracker App shuru ho raha hai..."
xdg-open http://localhost:5000 &
python3 app.py

