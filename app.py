import os
from flask import Flask, render_template, request, flash, jsonify
import requests
from datetime import datetime, timezone, timedelta

# Simple Flask weather app using OpenWeatherMap API

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", "weather-app-secret-key-2025")

# --- Configuration ---
# The user supplied API key (embedded as requested)
API_KEY = "589d9958561b3f1ab95f453fb664f5be"
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"


def get_weather_data(city_name: str):
    """Fetch weather data from OpenWeatherMap API.

    Returns a dict on success, or a dict with 'error' on failure.
    """
    if not API_KEY:
        return {"error": "API key not configured"}

    params = {
        "q": city_name,
        "appid": API_KEY,
        "units": "metric",
        "lang": "en",
    }

    try:
        resp = requests.get(BASE_URL, params=params, timeout=10)
        # If a non-200 status code is returned, return the parsed JSON (it often contains a message)
        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            return {"error": "Invalid response from weather service"}

        if resp.status_code != 200:
            # API returned an error (e.g., city not found)
            return data

        return data
    except requests.RequestException as exc:
        return {"error": f"Network error: {exc}"}


@app.route('/autocomplete')
def autocomplete():
    """Return a small list of city suggestions for the typed query using OpenWeather Geocoding API."""
    q = request.args.get('q', '').strip()
    if not q or len(q) < 2:
        return jsonify([])

    try:
        params = {"q": q, "limit": 6, "appid": API_KEY}
        resp = requests.get('http://api.openweathermap.org/geo/1.0/direct', params=params, timeout=5)
        data = resp.json()
        suggestions = []
        for item in data:
            name = item.get('name')
            state = item.get('state')
            country = item.get('country')
            display = name or ''
            if state:
                display += f", {state}"
            if country:
                display += f", {country}"
            suggestions.append({
                'name': name,
                'state': state,
                'country': country,
                'lat': item.get('lat'),
                'lon': item.get('lon'),
                'display': display,
            })
        return jsonify(suggestions)
    except Exception:
        return jsonify([])


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/weather", methods=["GET", "POST"])
def weather():
    if request.method == "POST":
        city = request.form.get("city", "").strip()
        if not city:
            flash("Please enter a city name.", "error")
            return render_template("weather.html")

        data = get_weather_data(city)

        if data is None:
            flash("Unexpected error fetching weather.", "error")
            return render_template("weather.html")

        # If API returned an 'error' key or non-200 cod, show it
        if "error" in data:
            flash(data["error"], "error")
            return render_template("weather.html")

        # OpenWeather uses 'cod' which can be int or string
        cod = data.get("cod")
        if cod and str(cod) != "200":
            msg = data.get("message", "Unable to fetch weather.")
            flash(msg.title() if isinstance(msg, str) else str(msg), "error")
            return render_template("weather.html")

        try:
            # Basic current weather info
            weather_obj = {
                "city": data.get("name"),
                "country": data.get("sys", {}).get("country"),
                "description": data.get("weather", [{}])[0].get("description", "").title(),
                "icon": data.get("weather", [{}])[0].get("icon", ""),
                "temperature": round(data.get("main", {}).get("temp", 0), 1),
                "feels_like": round(data.get("main", {}).get("feels_like", 0), 1),
                "humidity": data.get("main", {}).get("humidity"),
                "pressure": data.get("main", {}).get("pressure"),
                # convert m/s to km/h
                "wind_speed": round(data.get("wind", {}).get("speed", 0) * 3.6, 1),
            }

            # Try to fetch daily forecast (tomorrow) and timezone / local time using One Call API
            coord = data.get("coord") or {}
            lat = coord.get("lat")
            lon = coord.get("lon")
            if lat is not None and lon is not None:
                try:
                    onecall_params = {"lat": lat, "lon": lon, "exclude": "minutely,hourly,alerts", "appid": API_KEY, "units": "metric"}
                    oc = requests.get("https://api.openweathermap.org/data/2.5/onecall", params=onecall_params, timeout=8)
                    if oc.status_code == 200:
                        oc_data = oc.json()
                        # local time
                        current_dt = oc_data.get("current", {}).get("dt")
                        tz_offset = oc_data.get("timezone_offset", 0) or 0
                        if current_dt:
                            local_dt = datetime.utcfromtimestamp(current_dt + tz_offset)
                            weather_obj["local_time"] = local_dt.strftime("%A, %d %b %Y %H:%M")

                        # tomorrow forecast
                        daily = oc_data.get("daily", [])
                        if len(daily) > 1:
                            tom = daily[1]
                            weather_obj["tomorrow"] = {
                                "date": datetime.utcfromtimestamp(tom.get("dt", 0) + tz_offset).strftime("%A, %d %b"),
                                "desc": tom.get("weather", [{}])[0].get("description", "").title(),
                                "icon": tom.get("weather", [{}])[0].get("icon", ""),
                                "temp_day": round(tom.get("temp", {}).get("day", 0), 1),
                                "temp_min": round(tom.get("temp", {}).get("min", 0), 1),
                                "temp_max": round(tom.get("temp", {}).get("max", 0), 1),
                                "pop": int(round((tom.get("pop", 0) or 0) * 100)),
                            }
                except requests.RequestException:
                    # ignore One Call failures (we still show current weather)
                    pass
        except Exception:
            flash("Unexpected structure in weather response.", "error")
            return render_template("weather.html")

        return render_template("weather.html", weather=weather_obj, city=city)

    # GET
    return render_template("weather.html")


if __name__ == "__main__":
    # Run in debug for local development
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", 5000)), debug=True)
