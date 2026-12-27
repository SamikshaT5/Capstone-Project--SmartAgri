SmartAgri

A machine learning web application that gives crop recommendations, fertilizer suggestions and crop yield predictions.

Features
Crop recommendation from district, soil colour, N, P, K, pH, rainfall and temperature
Fertilizer suggestion from the same inputs plus the crop
Crop yield prediction
User accounts with private prediction history and farm reports
English, Marathi and Hindi interface
Admin page for retraining models
Tech stack

React, Vite, Tailwind CSS, FastAPI, scikit-learn, SQLite

Run locally (Windows)

Install Python 3.11 and Node.js LTS, then run this from the project folder:

powershell
py -3.11 start.py

The first run needs internet. It installs dependencies, builds the website and creates a .env file. Open http://127.0.0.1:8000 and register an account. Press Ctrl+C to stop.

The Admin page asks for the ADMIN_TOKEN value in .env.

Models and data
Task	Selected model	Test result
Crop	Random Forest	Macro F1 1.00
Fertilizer	Random Forest	Macro F1 0.93
Yield	Random Forest	R² 0.87
Crop and fertilizer data: backend/datasets/crop_fertilizer.csv, covering Kolhapur, Pune, Sangli, Satara and Solapur
Yield data: backend/datasets/crop_yield.csv
To retrain from the backend folder: ..\.venv\Scripts\python.exe -m ml.train_all
Limitations
Predictions are statistical estimates and have not been validated in the field.
The perfect crop score needs independent validation before it is relied on.
The yield unit is not specified in the dataset.
Hindi and Marathi PDF download needs NotoSansDevanagari-Regular.ttf in backend/fonts/. Without it, use the print preview.
This is an academic project for local use, not for public deployment.