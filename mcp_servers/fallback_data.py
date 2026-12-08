"""Offline data for the MCP servers: data only, no logic.

The servers use this when an external API fails (or LAB3_OFFLINE=1), and the
finance server uses it as its main source, since no free API gives travel costs.

ALL NUMBERS ARE ROUGH ESTIMATES for a course lab, not real prices or forecasts.
Keys of CITIES are lowercase city names; look up with CITIES.get(name.strip().lower()).
"""

# Per person, per day, in USD, for a "mid" travel style.
# Accommodation assumes a shared double room (half the room price).
COST_CATEGORIES = ("accommodation", "food", "local_transport", "activities")

# Multiply a city's mid-style cost by these to get the other styles.
STYLE_MULTIPLIERS = {
    "budget": {"accommodation": 0.4, "food": 0.6, "local_transport": 0.8, "activities": 0.5},
    "mid": {"accommodation": 1.0, "food": 1.0, "local_transport": 1.0, "activities": 1.0},
    "luxury": {"accommodation": 3.0, "food": 2.2, "local_transport": 2.5, "activities": 2.0},
}

# Used for a city that is not in CITIES. Mark the result as a generic estimate.
DEFAULT_DAILY_COST_USD = {"accommodation": 80, "food": 40, "local_transport": 10, "activities": 25}

# climate: average daily high / low in °C and number of rainy days, January..December.
CITIES = {
    "barcelona": {
        "country": "Spain",
        "currency": "EUR",
        "attractions": ["Sagrada Família", "Park Güell", "Gothic Quarter (Barri Gòtic)", "Casa Batlló",
                        "La Rambla and La Boqueria market", "Montjuïc and its castle", "Picasso Museum",
                        "Barceloneta beach"],
        "activities": ["Tapas crawl in El Born", "Flamenco show", "Bike tour along the seafront",
                       "Sunset at Bunkers del Carmel", "Day trip to Montserrat", "FC Barcelona stadium tour"],
        "daily_cost_usd": {"accommodation": 85, "food": 45, "local_transport": 10, "activities": 30},
        "climate": {"high_c": [14, 15, 17, 19, 22, 26, 29, 29, 26, 22, 17, 14],
                    "low_c": [5, 6, 8, 10, 13, 17, 20, 20, 17, 14, 9, 6],
                    "rain_days": [5, 5, 5, 7, 7, 4, 3, 5, 6, 7, 6, 6]},
    },
    "paris": {
        "country": "France",
        "currency": "EUR",
        "attractions": ["Eiffel Tower", "Louvre Museum", "Notre-Dame Cathedral", "Musée d'Orsay",
                        "Montmartre and Sacré-Cœur", "Arc de Triomphe and the Champs-Élysées",
                        "Palace of Versailles", "Le Marais"],
        "activities": ["Seine river cruise", "Picnic at the Champ de Mars", "Food tour in Saint-Germain",
                       "Cabaret show", "Day trip to Giverny", "Walk along the Canal Saint-Martin"],
        "daily_cost_usd": {"accommodation": 110, "food": 55, "local_transport": 12, "activities": 35},
        "climate": {"high_c": [7, 8, 12, 16, 20, 23, 25, 25, 21, 16, 10, 8],
                    "low_c": [3, 3, 5, 7, 11, 14, 16, 16, 13, 10, 6, 4],
                    "rain_days": [10, 9, 10, 9, 10, 8, 7, 7, 8, 10, 10, 11]},
    },
    "rome": {
        "country": "Italy",
        "currency": "EUR",
        "attractions": ["Colosseum", "Roman Forum and Palatine Hill", "Vatican Museums and Sistine Chapel",
                        "St. Peter's Basilica", "Pantheon", "Trevi Fountain", "Spanish Steps", "Trastevere"],
        "activities": ["Pasta-making class", "Vespa tour", "Evening walk through Piazza Navona",
                       "Catacombs tour on the Appian Way", "Gelato tasting", "Day trip to Tivoli"],
        "daily_cost_usd": {"accommodation": 90, "food": 45, "local_transport": 9, "activities": 30},
        "climate": {"high_c": [12, 14, 16, 19, 24, 28, 31, 31, 27, 22, 17, 13],
                    "low_c": [3, 4, 6, 8, 12, 16, 18, 19, 15, 12, 7, 4],
                    "rain_days": [7, 7, 7, 8, 6, 4, 2, 3, 5, 7, 9, 8]},
    },
    "london": {
        "country": "United Kingdom",
        "currency": "GBP",
        "attractions": ["British Museum", "Tower of London", "Westminster Abbey and Big Ben", "Buckingham Palace",
                        "Tate Modern", "Natural History Museum", "Camden Market", "Covent Garden"],
        "activities": ["West End musical", "Thames river boat", "Afternoon tea", "Walk across Tower Bridge",
                       "Borough Market food tour", "Day trip to Windsor"],
        "daily_cost_usd": {"accommodation": 120, "food": 55, "local_transport": 15, "activities": 35},
        "climate": {"high_c": [8, 9, 12, 15, 18, 21, 24, 23, 20, 16, 11, 9],
                    "low_c": [3, 3, 4, 6, 9, 12, 14, 14, 12, 9, 6, 4],
                    "rain_days": [11, 9, 9, 9, 8, 8, 7, 7, 8, 10, 10, 10]},
    },
    "lisbon": {
        "country": "Portugal",
        "currency": "EUR",
        "attractions": ["Belém Tower", "Jerónimos Monastery", "Alfama district", "São Jorge Castle",
                        "LX Factory", "Praça do Comércio", "Oceanário de Lisboa", "Miradouro da Senhora do Monte"],
        "activities": ["Ride tram 28", "Fado night in Alfama", "Pastel de nata tasting", "Day trip to Sintra",
                       "Surf lesson at Costa da Caparica", "Sunset cruise on the Tagus"],
        "daily_cost_usd": {"accommodation": 70, "food": 35, "local_transport": 8, "activities": 20},
        "climate": {"high_c": [15, 16, 19, 20, 22, 26, 28, 29, 27, 23, 18, 15],
                    "low_c": [8, 9, 11, 12, 14, 17, 18, 19, 18, 15, 11, 9],
                    "rain_days": [10, 9, 7, 9, 6, 2, 1, 1, 4, 8, 10, 11]},
    },
    "amsterdam": {
        "country": "Netherlands",
        "currency": "EUR",
        "attractions": ["Rijksmuseum", "Van Gogh Museum", "Anne Frank House", "Jordaan district", "Vondelpark",
                        "Dam Square and the Royal Palace", "NEMO Science Museum", "A'DAM Lookout"],
        "activities": ["Canal cruise", "Rent a bike", "Albert Cuyp market", "Day trip to Zaanse Schans",
                       "Cheese tasting", "Evening in De Pijp"],
        "daily_cost_usd": {"accommodation": 115, "food": 50, "local_transport": 10, "activities": 30},
        "climate": {"high_c": [6, 7, 10, 14, 18, 20, 22, 22, 19, 15, 10, 7],
                    "low_c": [1, 1, 3, 5, 8, 11, 13, 13, 11, 8, 4, 2],
                    "rain_days": [12, 10, 11, 9, 9, 9, 9, 10, 11, 12, 13, 12]},
    },
    "marrakesh": {
        "country": "Morocco",
        "currency": "MAD",
        "attractions": ["Jemaa el-Fnaa square", "Medina souks", "Koutoubia Mosque", "Bahia Palace",
                        "Jardin Majorelle", "Saadian Tombs", "Ben Youssef Madrasa", "El Badi Palace"],
        "activities": ["Hammam experience", "Moroccan cooking class", "Day trip to the Atlas Mountains",
                       "Camel ride in the Agafay desert", "Hot-air balloon at sunrise", "Rooftop dinner over the medina"],
        "daily_cost_usd": {"accommodation": 45, "food": 20, "local_transport": 6, "activities": 20},
        "climate": {"high_c": [19, 21, 24, 26, 30, 34, 38, 38, 33, 28, 23, 20],
                    "low_c": [6, 8, 10, 12, 15, 18, 21, 22, 19, 15, 10, 7],
                    "rain_days": [4, 4, 4, 4, 2, 1, 0, 1, 2, 3, 4, 4]},
    },
    "istanbul": {
        "country": "Turkey",
        "currency": "TRY",
        "attractions": ["Hagia Sophia", "Blue Mosque", "Topkapı Palace", "Grand Bazaar", "Basilica Cistern",
                        "Galata Tower", "Spice Bazaar", "Dolmabahçe Palace"],
        "activities": ["Bosphorus cruise", "Turkish bath", "Street-food tour in Kadıköy",
                       "Whirling dervish ceremony", "Ferry to the Princes' Islands", "Sunset at Pierre Loti hill"],
        "daily_cost_usd": {"accommodation": 55, "food": 25, "local_transport": 5, "activities": 20},
        "climate": {"high_c": [9, 9, 12, 16, 21, 26, 28, 29, 25, 20, 15, 11],
                    "low_c": [3, 3, 5, 8, 13, 17, 20, 21, 17, 13, 8, 5],
                    "rain_days": [12, 10, 9, 6, 5, 4, 2, 2, 5, 8, 9, 12]},
    },
    "tokyo": {
        "country": "Japan",
        "currency": "JPY",
        "attractions": ["Senso-ji Temple", "Meiji Shrine", "Shibuya Crossing", "Tokyo Skytree", "Shinjuku Gyoen",
                        "Tsukiji Outer Market", "teamLab Planets", "Imperial Palace East Gardens"],
        "activities": ["Sushi-making class", "Evening in Golden Gai", "Day trip to Nikko or Kamakura",
                       "Sumo morning practice", "Ramen tasting", "Akihabara arcades"],
        "daily_cost_usd": {"accommodation": 90, "food": 40, "local_transport": 12, "activities": 25},
        "climate": {"high_c": [10, 11, 14, 19, 23, 26, 30, 31, 27, 22, 17, 12],
                    "low_c": [1, 2, 5, 10, 15, 19, 23, 24, 21, 15, 9, 4],
                    "rain_days": [4, 6, 10, 10, 11, 13, 11, 8, 11, 9, 6, 4]},
    },
    "new york": {
        "country": "United States",
        "currency": "USD",
        "attractions": ["Central Park", "Metropolitan Museum of Art", "Statue of Liberty", "Times Square",
                        "Brooklyn Bridge", "Empire State Building", "The High Line", "9/11 Memorial & Museum"],
        "activities": ["Broadway show", "Walk across the Brooklyn Bridge", "Food tour in Chinatown",
                       "Jazz club in Harlem", "Staten Island Ferry", "Bike ride in Central Park"],
        "daily_cost_usd": {"accommodation": 150, "food": 60, "local_transport": 12, "activities": 40},
        "climate": {"high_c": [4, 6, 10, 17, 22, 27, 29, 28, 24, 18, 12, 6],
                    "low_c": [-3, -2, 2, 7, 12, 18, 21, 20, 16, 10, 5, 0],
                    "rain_days": [10, 9, 11, 11, 11, 10, 10, 9, 8, 8, 9, 10]},
    },
    "dubai": {
        "country": "United Arab Emirates",
        "currency": "AED",
        "attractions": ["Burj Khalifa", "Dubai Mall and Fountain", "Al Fahidi Historical District",
                        "Dubai Creek and the souks", "Palm Jumeirah", "Museum of the Future", "Dubai Marina",
                        "Jumeirah Mosque"],
        "activities": ["Desert safari", "Abra boat across the Creek", "Indoor skiing at Ski Dubai",
                       "Dhow dinner cruise", "Beach day at JBR", "Gold and spice souk walk"],
        "daily_cost_usd": {"accommodation": 110, "food": 45, "local_transport": 12, "activities": 45},
        "climate": {"high_c": [24, 25, 28, 33, 38, 40, 41, 41, 39, 35, 30, 26],
                    "low_c": [14, 15, 18, 21, 25, 28, 30, 30, 27, 23, 19, 16],
                    "rain_days": [2, 2, 2, 1, 0, 0, 0, 0, 0, 0, 1, 2]},
    },
    "bangkok": {
        "country": "Thailand",
        "currency": "THB",
        "attractions": ["Grand Palace", "Wat Pho", "Wat Arun", "Chatuchak Weekend Market", "Jim Thompson House",
                        "Lumphini Park", "Chinatown (Yaowarat)", "Asiatique riverfront"],
        "activities": ["Thai cooking class", "Longtail boat on the canals", "Thai massage",
                       "Day trip to Ayutthaya", "Rooftop bar evening", "Floating market visit"],
        "daily_cost_usd": {"accommodation": 40, "food": 20, "local_transport": 6, "activities": 15},
        "climate": {"high_c": [32, 33, 34, 35, 34, 33, 33, 33, 32, 32, 32, 31],
                    "low_c": [22, 24, 25, 26, 26, 26, 25, 25, 25, 25, 24, 22],
                    "rain_days": [2, 2, 4, 6, 16, 17, 18, 20, 21, 17, 6, 1]},
    },
}

# Approximate units of each currency per 1 USD (offline fallback only; can be stale).
# Note: the ECB rates behind Frankfurter do NOT include MAD, AED or EGP, so those
# conversions always need this table.
FALLBACK_RATES_PER_USD = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.78,
    "CHF": 0.86,
    "CAD": 1.38,
    "AUD": 1.53,
    "JPY": 150.0,
    "CNY": 7.2,
    "TRY": 42.0,
    "THB": 34.0,
    "MAD": 9.8,
    "AED": 3.6725,
    "EGP": 49.0,
}

# WMO weather codes returned by Open-Meteo (field "weather_code") -> short description.
WMO_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "freezing fog",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    56: "freezing drizzle", 57: "heavy freezing drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    66: "freezing rain", 67: "heavy freezing rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains",
    80: "light showers", 81: "showers", 82: "violent showers",
    85: "snow showers", 86: "heavy snow showers",
    95: "thunderstorm", 96: "thunderstorm with hail", 99: "severe thunderstorm with hail",
}
