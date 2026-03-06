import requests
from flask import Flask, render_template, request

app = Flask(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# WMO Weather interpretation codes → (description, emoji icon)
WMO_CODES = {
    0: ("Clear sky", "☀️"),
    1: ("Mainly clear", "🌤️"),
    2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"),
    48: ("Depositing rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"),
    53: ("Moderate drizzle", "🌦️"),
    55: ("Dense drizzle", "🌧️"),
    56: ("Light freezing drizzle", "🌧️"),
    57: ("Dense freezing drizzle", "🌧️"),
    61: ("Slight rain", "🌦️"),
    63: ("Moderate rain", "🌧️"),
    65: ("Heavy rain", "🌧️"),
    66: ("Light freezing rain", "🌧️"),
    67: ("Heavy freezing rain", "🌧️"),
    71: ("Slight snowfall", "🌨️"),
    73: ("Moderate snowfall", "🌨️"),
    75: ("Heavy snowfall", "❄️"),
    77: ("Snow grains", "❄️"),
    80: ("Slight rain showers", "🌦️"),
    81: ("Moderate rain showers", "🌧️"),
    82: ("Violent rain showers", "⛈️"),
    85: ("Slight snow showers", "🌨️"),
    86: ("Heavy snow showers", "❄️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm with slight hail", "⛈️"),
    99: ("Thunderstorm with heavy hail", "⛈️"),
}


@app.route("/", methods=["GET", "POST"])
def index():
    weather = None
    error = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()

        if not city or len(city) > 100:
            error = "Please enter a valid city name."
        else:
            try:
                # Step 1: Geocode the city name
                geo_resp = requests.get(
                    GEOCODING_URL,
                    params={"name": city, "count": 1, "language": "en"},
                    timeout=5,
                )
                geo_data = geo_resp.json()

                if "results" not in geo_data or not geo_data["results"]:
                    error = f"City '{city}' not found. Please check the spelling."
                else:
                    location = geo_data["results"][0]
                    lat = location["latitude"]
                    lon = location["longitude"]
                    city_name = location["name"]
                    country = location.get("country_code", "")

                    # Step 2: Fetch current weather
                    wx_resp = requests.get(
                        WEATHER_URL,
                        params={
                            "latitude": lat,
                            "longitude": lon,
                            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                        },
                        timeout=5,
                    )
                    wx_data = wx_resp.json()
                    current = wx_data["current"]

                    code = current["weather_code"]
                    description, icon = WMO_CODES.get(code, ("Unknown", "❓"))

                    weather = {
                        "city": city_name,
                        "country": country,
                        "temp": round(current["temperature_2m"]),
                        "description": description,
                        "icon": icon,
                        "humidity": current["relative_humidity_2m"],
                        "wind": current["wind_speed_10m"],
                    }

            except requests.exceptions.Timeout:
                error = "Request timed out. Please try again."
            except requests.exceptions.ConnectionError:
                error = "Could not connect to the weather service."
            except (KeyError, ValueError):
                error = "Unexpected response from the weather service."

    return render_template("index.html", weather=weather, error=error)


if __name__ == "__main__":
    app.run(debug=True)
