# Weather App (OpenWeatherMap)

Simple Flask-based weather app that uses the OpenWeatherMap API to fetch current weather for a given city.

Getting started (Windows PowerShell):

1. Install dependencies

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Set your OpenWeather API key (replace with your actual key)

```powershell
$env:OPENWEATHER_API_KEY = "YOUR_API_KEY_HERE"
$env:FLASK_ENV = "development"
```

Alternatively, copy `.env.example` to `.env` and fill in your key; `python-dotenv` will load it during development.

3. Run the app

```powershell
# Run directly
python .\app.py

# or, if you prefer using flask CLI
$env:FLASK_APP = "app.py"
flask run
```

4. Open http://127.0.0.1:5000 in your browser and use the search form to get weather.

Notes
- The app reads `OPENWEATHER_API_KEY` from the environment.
- Wind speed from OpenWeather is converted from m/s to km/h in the UI.
