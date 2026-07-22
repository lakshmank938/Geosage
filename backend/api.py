import requests
import json
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime

class LocationAnalyzer:
    def __init__(self):
        # Free API endpoints (no API keys required)
        self.weather_api = "https://api.open-meteo.com/v1/forecast"
        self.flood_api = "https://flood-api.open-meteo.com/v1/flood"
        self.overpass_api = "https://overpass-api.de/api/interpreter"
        self.nominatim_api = "https://nominatim.openstreetmap.org/reverse"

        # Headers for respectful API usage
        self.headers = {
            "User-Agent": "LocationAnalyzer/1.0 (risk-assessment-tool)"
        }

        # Indian flood-prone areas (based on historical data)
        self.high_flood_risk_areas = {
            "Assam": ["Brahmaputra Valley", "Barak Valley"],
            "Bihar": ["North Bihar", "Kosi Region", "Gandak Region"],
            "West Bengal": ["North Bengal", "Hooghly Basin", "Damodar Valley"],
            "Uttar Pradesh": ["Eastern UP", "Ganga Basin", "Gomti Basin"],
            "Odisha": ["Coastal Odisha", "Mahanadi Delta"],
            "Andhra Pradesh": ["Krishna Delta", "Godavari Delta"],
            "Telangana": ["Krishna Basin", "Godavari Basin"],
            "Kerala": ["Western Ghats", "Periyar Basin", "Pamba Basin"],
            "Karnataka": ["Coastal Karnataka", "Cauvery Basin"],
            "Tamil Nadu": ["Cauvery Delta", "Vaigai Basin"],
            "Gujarat": ["Saurashtra", "Narmada Basin"],
            "Maharashtra": ["Konkan", "Western Maharashtra"],
            "Jharkhand": ["Damodar Basin", "Subarnarekha Basin"],
            "Chhattisgarh": ["Mahanadi Basin"],
            "Madhya Pradesh": ["Narmada Basin", "Chambal Basin"]
        }

    def get_weather_analysis(self, lat: float, lon: float) -> Dict:
        """Get comprehensive weather analysis using Open-Meteo API"""
        try:
            print(f"🌤️ Analyzing weather for coordinates: {lat:.4f}, {lon:.4f}")

            # Current weather and 7-day forecast
            params = {
                'latitude': lat,
                'longitude': lon,
                'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,weather_code,wind_speed_10m,wind_direction_10m',
                'daily': 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,rain_sum,wind_speed_10m_max',
                'timezone': 'Asia/Kolkata',
                'forecast_days': 7
            }

            response = requests.get(self.weather_api, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            current = data.get('current', {})
            daily = data.get('daily', {})

            # Weather code interpretation
            weather_codes = {
                0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
                45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle", 53: "Moderate drizzle",
                55: "Dense drizzle", 56: "Light freezing drizzle", 57: "Dense freezing drizzle",
                61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
                66: "Light freezing rain", 67: "Heavy freezing rain", 71: "Slight snow fall",
                73: "Moderate snow fall", 75: "Heavy snow fall", 77: "Snow grains",
                80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
                85: "Slight snow showers", 86: "Heavy snow showers", 95: "Thunderstorm",
                96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
            }

            current_weather_desc = weather_codes.get(current.get('weather_code'), "Unknown")

            # Risk assessment based on weather
            weather_risk = "Low"
            risk_factors = []

            temp = current.get('temperature_2m', 0)
            humidity = current.get('relative_humidity_2m', 0)
            wind_speed = current.get('wind_speed_10m', 0)
            precipitation = current.get('precipitation', 0)

            if temp > 40:
                risk_factors.append("Extreme heat")
                weather_risk = "High"
            elif temp < 5:
                risk_factors.append("Extreme cold")
                weather_risk = "Medium"

            if humidity > 85:
                risk_factors.append("High humidity")
                weather_risk = "Medium" if weather_risk == "Low" else weather_risk

            if wind_speed > 25:
                risk_factors.append("High wind speed")
                weather_risk = "High"
            elif wind_speed > 15:
                risk_factors.append("Moderate wind")
                weather_risk = "Medium" if weather_risk == "Low" else weather_risk

            if precipitation > 10:
                risk_factors.append("Heavy precipitation")
                weather_risk = "High"
            elif precipitation > 2:
                risk_factors.append("Moderate precipitation")
                weather_risk = "Medium" if weather_risk == "Low" else weather_risk

            # Business decision factors
            business_impact = self.assess_weather_business_impact(current, daily)

            weather_analysis = {
                "current_conditions": {
                    "temperature_c": current.get('temperature_2m'),
                    "feels_like_c": current.get('apparent_temperature'),
                    "humidity_percent": current.get('relative_humidity_2m'),
                    "weather_description": current_weather_desc,
                    "wind_speed_kmh": current.get('wind_speed_10m'),
                    "wind_direction": current.get('wind_direction_10m'),
                    "precipitation_mm": current.get('precipitation'),
                    "rain_mm": current.get('rain')
                },
                "7_day_outlook": {
                    "max_temp_range": f"{min(daily.get('temperature_2m_max', []))}°C to {max(daily.get('temperature_2m_max', []))}°C",
                    "min_temp_range": f"{min(daily.get('temperature_2m_min', []))}°C to {max(daily.get('temperature_2m_min', []))}°C",
                    "total_precipitation": f"{sum(daily.get('precipitation_sum', []))} mm",
                    "rainy_days": len([x for x in daily.get('precipitation_sum', []) if x > 1])
                },
                "risk_assessment": {
                    "weather_risk_level": weather_risk,
                    "risk_factors": risk_factors if risk_factors else ["No significant risks"],
                    "business_suitability": business_impact["suitability"],
                    "recommended_actions": business_impact["recommendations"]
                },
                "data_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            return {"status": "success", "data": weather_analysis}

        except Exception as e:
            print(f"Weather analysis failed: {e}")
            return {"status": "failed", "error": str(e)}

    def assess_weather_business_impact(self, current: Dict, daily: Dict) -> Dict:
        """Assess business implications of weather conditions"""
        temp = current.get('temperature_2m', 20)
        humidity = current.get('relative_humidity_2m', 50)
        wind_speed = current.get('wind_speed_10m', 5)
        precipitation = current.get('precipitation', 0)

        upcoming_rain_days = len([x for x in daily.get('precipitation_sum', []) if x > 2])
        max_upcoming_temp = max(daily.get('temperature_2m_max', [25]))

        recommendations = []
        suitability = "Good"

        # Temperature-based recommendations
        if temp > 40 or max_upcoming_temp > 42:
            recommendations.append("Consider heat wave contingency plans")
            recommendations.append("Ensure adequate cooling arrangements")
            suitability = "Challenging"
        elif temp < 10:
            recommendations.append("Cold weather preparations needed")
            suitability = "Moderate"

        # Precipitation-based recommendations
        if precipitation > 5 or upcoming_rain_days >= 4:
            recommendations.append("Heavy rain expected - plan for delivery delays")
            recommendations.append("Waterproofing and drainage important")
            suitability = "Challenging"
        elif upcoming_rain_days >= 2:
            recommendations.append("Moderate rain expected - minor delays possible")

        # Wind-based recommendations
        if wind_speed > 20:
            recommendations.append("High winds - secure outdoor equipment")
            suitability = "Challenging"

        # Humidity-based recommendations
        if humidity > 80:
            recommendations.append("High humidity - ventilation important")

        if not recommendations:
            recommendations.append("Weather conditions are favorable for operations")

        return {
            "suitability": suitability,
            "recommendations": recommendations
        }

    def get_flood_risk_analysis(self, lat: float, lon: float, state: str = None, district: str = None) -> Dict:
        """Analyze flood risk using multiple data sources"""
        try:
            print(f"🌊 Analyzing flood risk for coordinates: {lat:.4f}, {lon:.4f}")

            risk_analysis = {
                "historical_risk": "Unknown",
                "current_river_data": None,
                "regional_assessment": "Low",
                "risk_factors": [],
                "monsoon_vulnerability": "Unknown"
            }

            # If state/district provided, assess historical and regional risk
            if state:
                state_risk = self.assess_regional_flood_risk(state, district, lat, lon)
                risk_analysis.update(state_risk)
            else:
                # Attempt to reverse geocode to get state/district for better flood assessment
                location_info = self._reverse_geocode(lat, lon)
                if location_info["status"] == "success":
                    state = location_info["data"].get("state")
                    district = location_info["data"].get("county") or location_info["data"].get("city")
                    if state:
                        state_risk = self.assess_regional_flood_risk(state, district, lat, lon)
                        risk_analysis.update(state_risk)


            # Try to get river discharge data from Open-Meteo Flood API
            try:
                flood_params = {
                    'latitude': lat,
                    'longitude': lon,
                    'daily': 'river_discharge',
                    'past_days': 7,
                    'forecast_days': 7
                }

                response = requests.get(self.flood_api, params=flood_params, timeout=10)
                if response.status_code == 200:
                    flood_data = response.json()
                    daily_data = flood_data.get('daily', {})

                    if daily_data.get('river_discharge'):
                        discharge_values = daily_data['river_discharge']
                        recent_discharge = discharge_values[-7:] if len(discharge_values) >= 7 else discharge_values
                        avg_discharge = sum(recent_discharge) / len(recent_discharge) if recent_discharge else 0

                        risk_analysis["current_river_data"] = {
                            "average_discharge_m3s": round(avg_discharge, 2),
                            "recent_trend": "Increasing" if len(recent_discharge) > 1 and recent_discharge[-1] > recent_discharge[0] else "Stable",
                            "data_available": len(recent_discharge) > 0
                        }

                        # Assess risk based on discharge levels
                        if avg_discharge > 1000:
                            risk_analysis["risk_factors"].append("High river discharge levels")
                            risk_analysis["regional_assessment"] = "High"
                        elif avg_discharge > 500:
                            risk_analysis["risk_factors"].append("Elevated river discharge")
                            risk_analysis["regional_assessment"] = "Medium"

            except Exception as e:
                print(f"River discharge data unavailable: {e}")

            # Elevation-based assessment (coastal vs inland)
            elevation_risk = self.assess_elevation_risk(lat, lon)
            risk_analysis["elevation_factor"] = elevation_risk

            # Monsoon season considerations
            current_month = datetime.now().month
            if current_month in [6, 7, 8, 9]:  # Monsoon months
                risk_analysis["monsoon_vulnerability"] = "High"
                risk_analysis["risk_factors"].append("Current monsoon season")
            elif current_month in [5, 10]:  # Pre/post monsoon
                risk_analysis["monsoon_vulnerability"] = "Medium"
                risk_analysis["risk_factors"].append("Monsoon transition period")
            else:
                risk_analysis["monsoon_vulnerability"] = "Low"

            # Final risk assessment
            risk_score = self.calculate_flood_risk_score(risk_analysis)
            risk_analysis["overall_risk_level"] = risk_score["level"]
            risk_analysis["confidence"] = risk_score["confidence"]
            risk_analysis["recommendations"] = self.get_flood_recommendations(risk_score["level"])

            return {"status": "success", "data": risk_analysis}

        except Exception as e:
            print(f"Flood risk analysis failed: {e}")
            return {"status": "failed", "error": str(e)}

    def assess_regional_flood_risk(self, state: str, district: str, lat: float, lon: float) -> Dict:
        """Assess flood risk based on regional historical data"""
        risk_data = {
            "historical_risk": "Low",
            "regional_assessment": "Low",
            "risk_factors": []
        }

        state_normalized = state.strip().title() if state else ""
        district_normalized = district.strip().title() if district else ""

        # Check if state is in high-risk areas
        if state_normalized in self.high_flood_risk_areas:
            high_risk_regions = self.high_flood_risk_areas[state_normalized]
            risk_data["historical_risk"] = "Medium"
            risk_data["regional_assessment"] = "Medium"
            risk_data["risk_factors"].append(f"{state_normalized} has historical flood records")

            # Check specific regions within the state
            for region in high_risk_regions:
                if district_normalized and region.lower() in district_normalized.lower():
                    risk_data["historical_risk"] = "High"
                    risk_data["regional_assessment"] = "High"
                    risk_data["risk_factors"].append(f"{district_normalized} is in high-risk {region}")
                    break

        # Geographic risk factors based on coordinates
        # These are broad approximations for India
        if lat < 15:  # Southern India - generally cyclone prone coastal areas
            risk_data["risk_factors"].append("Potential cyclone impact zone")
            if risk_data["regional_assessment"] == "Low":
                risk_data["regional_assessment"] = "Medium"
        elif lat > 26 and lon < 85:  # Northern India - Gangetic plains, river flood prone
            risk_data["risk_factors"].append("Major river basin region (e.g., Ganga, Brahmaputra)")
            if risk_data["regional_assessment"] == "Low":
                risk_data["regional_assessment"] = "Medium"
        elif lat > 20 and lon > 85: # Eastern coast - Odisha, West Bengal, cyclone & delta flood prone
            risk_data["risk_factors"].append("Bay of Bengal coastal/delta region - cyclone and river flood risk")
            if risk_data["regional_assessment"] == "Low":
                risk_data["regional_assessment"] = "Medium"

        # Coastal areas (more refined approximation for India's coastline)
        # West Coast: Gujarat, Maharashtra, Karnataka, Kerala (longitudes 70-77 approx)
        # East Coast: Tamil Nadu, Andhra Pradesh, Odisha, West Bengal (longitudes 79-88 approx)
        if (70 <= lon <= 77 and 8 <= lat <= 23) or \
           (79 <= lon <= 88 and 8 <= lat <= 23):
            risk_data["risk_factors"].append("Coastal proximity - storm surge and heavy rainfall risk")
            risk_data["regional_assessment"] = "Medium" if risk_data["regional_assessment"] == "Low" else risk_data["regional_assessment"]

        return risk_data

    def assess_elevation_risk(self, lat: float, lon: float) -> Dict:
        """Assess flood risk based on approximate elevation patterns"""
        # This is a simplified elevation assessment based on geographic patterns
        elevation_assessment = {
            "category": "Unknown",
            "flood_susceptibility": "Medium"
        }

        # Approximate elevation patterns in India
        # Southern Coastal Plains (e.g., Tamil Nadu, parts of Kerala, AP)
        if lat < 14 and lon > 77:
            elevation_assessment = {"category": "Low-lying Coastal Plains", "flood_susceptibility": "High"}
        # Western Ghats / High elevation in South
        elif 8 <= lat <= 20 and 73 <= lon <= 77:
            elevation_assessment = {"category": "Hilly/Plateau Region (Western Ghats)", "flood_susceptibility": "Low"}
        # Indo-Gangetic Plains (Northern India)
        elif 25 <= lat <= 30 and 75 <= lon <= 88:
            elevation_assessment = {"category": "Flat Riverine Plains (Gangetic)", "flood_susceptibility": "High"}
        # Eastern Deltas (e.g., Bengal, Mahanadi)
        elif lat > 20 and lon > 85:
            elevation_assessment = {"category": "River Delta Region", "flood_susceptibility": "High"}
        # Central Indian Plateau
        elif 18 <= lat <= 25 and 75 <= lon <= 85:
            elevation_assessment = {"category": "Central Plateau Region", "flood_susceptibility": "Medium"}
        else:
            elevation_assessment = {"category": "Moderate Elevation/Mixed Terrain", "flood_susceptibility": "Medium"}

        return elevation_assessment

    def calculate_flood_risk_score(self, risk_data: Dict) -> Dict:
        """Calculate overall flood risk score"""
        score = 0
        factors = 0

        # Historical risk scoring
        hist_risk = risk_data.get("historical_risk", "Low")
        if hist_risk == "High":
            score += 3
        elif hist_risk == "Medium":
            score += 2
        else:
            score += 1
        factors += 1

        # Regional assessment scoring
        regional = risk_data.get("regional_assessment", "Low")
        if regional == "High":
            score += 3
        elif regional == "Medium":
            score += 2
        else:
            score += 1
        factors += 1

        # Monsoon vulnerability
        monsoon = risk_data.get("monsoon_vulnerability", "Low")
        if monsoon == "High":
            score += 2
        elif monsoon == "Medium":
            score += 1
        factors += 1

        # River discharge data (if available and relevant)
        if risk_data.get("current_river_data") and risk_data["current_river_data"]["data_available"]:
            discharge = risk_data["current_river_data"].get("average_discharge_m3s", 0)
            if discharge > 1000:
                score += 3
            elif discharge > 500:
                score += 2
            elif discharge > 100:
                score += 1
            factors += 1
        # If river data is not available, but area is identified as river basin, add some score
        elif "Major river basin region" in risk_data.get("risk_factors", []):
            score += 1 # Minor increase if no current data but historically riverine
            factors += 1

        # Elevation factor
        elevation_susceptibility = risk_data.get("elevation_factor", {}).get("flood_susceptibility", "Medium")
        if elevation_susceptibility == "High":
            score += 2
        elif elevation_susceptibility == "Medium":
            score += 1
        factors += 1

        # Calculate final score
        if factors > 0:
            avg_score = score / factors
            if avg_score >= 2.5:
                risk_level = "High"
                confidence = "High"
            elif avg_score >= 1.8:
                risk_level = "Medium"
                confidence = "Medium"
            else:
                risk_level = "Low"
                confidence = "Medium"
        else:
            risk_level = "Unknown"
            confidence = "Low"

        return {"level": risk_level, "confidence": confidence}

    def get_flood_recommendations(self, risk_level: str) -> List[str]:
        """Get flood risk recommendations based on risk level"""
        recommendations = {
            "High": [
                "Implement comprehensive flood preparedness plan",
                "Consider flood insurance for property and operations",
                "Establish emergency evacuation procedures",
                "Install flood monitoring and early warning systems",
                "Avoid basement storage of valuable items",
                "Plan alternative operational locations"
            ],
            "Medium": [
                "Develop basic flood contingency plans",
                "Monitor weather and water level alerts",
                "Keep emergency supplies readily available",
                "Review and update drainage systems",
                "Consider waterproofing measures"
            ],
            "Low": [
                "Maintain awareness of seasonal weather patterns",
                "Keep basic emergency contact information updated",
                "Monitor local weather alerts during monsoon season"
            ],
            "Unknown": [
                "Exercise caution due to insufficient data. Monitor local news and official advisories."
            ]
        }

        return recommendations.get(risk_level, ["Monitor local conditions and stay informed"])

    def _reverse_geocode(self, lat: float, lon: float) -> Dict:
        """Reverse geocode coordinates to get address details (e.g., state, district)."""
        try:
            params = {
                'lat': lat,
                'lon': lon,
                'format': 'json',
                'zoom': 10 # Adjust zoom level for desired detail
            }
            response = requests.get(self.nominatim_api, params=params, headers=self.headers, timeout=5)
            response.raise_for_status()
            data = response.json()
            address = data.get('address', {})
            return {
                "status": "success",
                "data": {
                    "display_name": data.get('display_name'),
                    "city": address.get('city'),
                    "county": address.get('county'),
                    "state": address.get('state'),
                    "country": address.get('country')
                }
            }
        except Exception as e:
            print(f"Reverse geocoding failed: {e}")
            return {"status": "failed", "error": str(e)}

    def get_popular_landmarks(self, lat: float, lon: float, radius: int = 5000) -> Dict:
        """Get popular landmarks and points of interest using Overpass API"""
        try:
            print(f"🏛️ Finding popular landmarks within {radius/1000}km")

            # Comprehensive query for various landmarks
            query = f"""
            [out:json][timeout:30];
            (
              node(around:{radius},{lat},{lon})["tourism"~"attraction|museum|monument|viewpoint"];
              way(around:{radius},{lat},{lon})["tourism"~"attraction|museum|monument|viewpoint"];
              node(around:{radius},{lat},{lon})["amenity"~"place_of_worship|university|hospital"];
              way(around:{radius},{lat},{lon})["amenity"~"place_of_worship|university|hospital"];
              node(around:{radius},{lat},{lon})["leisure"~"park|stadium|sports_centre"];
              way(around:{radius},{lat},{lon})["leisure"~"park|stadium|sports_centre"];
              node(around:{radius},{lat},{lon})["shop"="mall"];
              way(around:{radius},{lat},{lon})["shop"="mall"];
              node(around:{radius},{lat},{lon})["historic"];
              way(around:{radius},{lat},{lon})["historic"];
            );
            out center meta;
            """

            response = requests.post(
                self.overpass_api,
                data={'data': query},
                timeout=35,
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()

            landmarks = []
            categories = {
                "tourism": "Tourist Attraction",
                "amenity": "Public Amenity",
                "leisure": "Recreation",
                "shop": "Shopping",
                "historic": "Historical Site"
            }

            for element in data.get('elements', []):
                try:
                    # Get coordinates
                    if element['type'] == 'node':
                        elem_lat, elem_lon = element['lat'], element['lon']
                    elif element['type'] in ['way', 'relation'] and 'center' in element:
                        elem_lat, elem_lon = element['center']['lat'], element['center']['lon']
                    else:
                        continue

                    tags = element.get('tags', {})
                    name = tags.get('name', '').strip()

                    if not name or len(name) < 3:
                        continue

                    # Calculate distance
                    distance = self.calculate_distance(lat, lon, elem_lat, elem_lon)

                    # Determine category
                    category = "Other"
                    for tag_key in categories:
                        if tag_key in tags:
                            category = categories[tag_key]
                            break

                    landmark_data = {
                        'name': name,
                        'category': category,
                        'distance_km': round(distance, 2),
                        'coordinates': {'lat': elem_lat, 'lon': elem_lon}
                    }

                    # Add specific details based on type
                    if 'tourism' in tags:
                        landmark_data['type'] = tags['tourism']
                    elif 'amenity' in tags:
                        landmark_data['type'] = tags['amenity']
                    elif 'leisure' in tags:
                        landmark_data['type'] = tags['leisure']
                    elif 'historic' in tags:
                        landmark_data['type'] = tags['historic']

                    landmarks.append(landmark_data)

                except Exception as e:
                    continue

            # Sort by distance and categorize
            landmarks.sort(key=lambda x: x['distance_km'])

            # Group by category
            categorized = {}
            for landmark in landmarks[:20]:  # Top 20 closest
                cat = landmark['category']
                if cat not in categorized:
                    categorized[cat] = []
                categorized[cat].append(landmark)

            landmark_analysis = {
                "total_landmarks_found": len(landmarks),
                "landmarks_by_category": categorized,
                "closest_landmarks": landmarks[:5],
                "search_radius_km": radius/1000,
                "notable_features": self.identify_notable_features(landmarks)
            }

            return {"status": "success", "data": landmark_analysis}

        except Exception as e:
            print(f"Landmark search failed: {e}")
            return {"status": "failed", "error": str(e)}

    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points using Haversine formula"""
        import math
        R = 6371  # Earth's radius in kilometers

        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)

        a = (math.sin(delta_lat/2)**2 +
              math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        return R * c

    def identify_notable_features(self, landmarks: List[Dict]) -> List[str]:
        """Identify notable features about the area based on landmarks"""
        features = []
        categories = {}

        for landmark in landmarks:
            cat = landmark['category']
            categories[cat] = categories.get(cat, 0) + 1

        if categories.get('Tourist Attraction', 0) >= 3:
            features.append("High tourist activity area")
        if categories.get('Historical Site', 0) >= 2:
            features.append("Rich historical significance")
        if categories.get('Recreation', 0) >= 3:
            features.append("Good recreational facilities")
        if categories.get('Public Amenity', 0) >= 5:
            features.append("Well-developed infrastructure")
        if categories.get('Shopping', 0) >= 2:
            features.append("Good shopping facilities")

        if not features:
            features.append("Developing area with basic amenities")

        return features

    def get_delivery_hubs(self, lat: float, lon: float, radius: int = 10000) -> Dict:
        """Find potential delivery hubs like logistics centers, warehouses, major markets"""
        try:
            print(f"📦 Searching for delivery hubs within {radius/1000}km")

            query = f"""
            [out:json][timeout:25];
            (
              node(around:{radius},{lat},{lon})["building"~"warehouse|logistics"];
              way(around:{radius},{lat},{lon})["building"~"warehouse|logistics"];
              node(around:{radius},{lat},{lon})["amenity"~"post_office|courier"];
              way(around:{radius},{lat},{lon})["amenity"~"post_office|courier"];
              node(around:{radius},{lat},{lon})["shop"~"supermarket|mall|department_store"];
              way(around:{radius},{lat},{lon})["shop"~"supermarket|mall|department_store"];
              node(around:{radius},{lat},{lon})["landuse"="industrial"];
              way(around:{radius},{lat},{lon})["landuse"="industrial"];
            );
            out center meta;
            """

            response = requests.post(
                self.overpass_api,
                data={'data': query},
                timeout=30,
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()

            hubs = []
            for element in data.get('elements', []):
                try:
                    # Get coordinates
                    if element['type'] == 'node':
                        elem_lat, elem_lon = element['lat'], element['lon']
                    elif element['type'] in ['way', 'relation'] and 'center' in element:
                        elem_lat, elem_lon = element['center']['lat'], element['center']['lon']
                    else:
                        continue

                    tags = element.get('tags', {})
                    name = tags.get('name', 'Unnamed Hub').strip()

                    # Calculate distance
                    distance = self.calculate_distance(lat, lon, elem_lat, elem_lon)

                    # Determine hub type
                    hub_type = "General"
                    if 'building' in tags:
                        hub_type = f"{tags['building'].title()} Facility"
                    elif 'amenity' in tags:
                        hub_type = f"{tags['amenity'].replace('_', ' ').title()}"
                    elif 'shop' in tags:
                        hub_type = f"{tags['shop'].replace('_', ' ').title()}"
                    elif 'landuse' in tags:
                        hub_type = f"{tags['landuse'].title()} Zone"

                    hub_data = {
                        'name': name,
                        'type': hub_type,
                        'distance_km': round(distance, 2),
                        'coordinates': {'lat': elem_lat, 'lon': elem_lon}
                    }

                    hubs.append(hub_data)

                except Exception as e:
                    continue

            # Sort by distance
            hubs.sort(key=lambda x: x['distance_km'])

            hub_analysis = {
                "total_hubs_found": len(hubs),
                "nearest_hubs": hubs[:10],
                "hub_density": "High" if len(hubs) > 10 else "Medium" if len(hubs) > 5 else "Low",
                "delivery_feasibility": "Good" if len(hubs) >= 3 else "Moderate" if len(hubs) >= 1 else "Limited"
            }

            return {"status": "success", "data": hub_analysis}

        except Exception as e:
            print(f"Delivery hub search failed: {e}")
            return {"status": "failed", "error": str(e)}

    def comprehensive_location_analysis(self, lat: float, lon: float) -> Dict:
        """Perform comprehensive analysis of a location given latitude and longitude."""
        # Get location info
        location_info = self._reverse_geocode(lat, lon)
        state = None
        district = None
        display_name = "Unknown Location"

        if location_info["status"] == "success":
            state = location_info["data"].get("state")
            district = location_info["data"].get("county") or location_info["data"].get("city")
            display_name = location_info["data"].get("display_name", display_name)

        full_analysis = {
            "input_coordinates": {"latitude": lat, "longitude": lon},
            "identified_location": display_name,
            "regional_info": {"state": state, "district": district}
        }

        # Get all analyses
        weather_result = self.get_weather_analysis(lat, lon)
        flood_result = self.get_flood_risk_analysis(lat, lon, state=state, district=district)
        landmarks_result = self.get_popular_landmarks(lat, lon)

        full_analysis.update({
            "weather_analysis": weather_result,
            "flood_risk_analysis": flood_result,
            "popular_landmarks_analysis": landmarks_result
        })

        return {"status": "success", "data": full_analysis}

if __name__ == "__main__":
    analyzer = LocationAnalyzer()

    try:
        input_lat = float(input("Enter Latitude : "))
        input_lon = float(input("Enter Longitude : "))
    except ValueError:
        print("Invalid input. Please enter numerical values for latitude and longitude.")
        exit(1)

    analysis_report = analyzer.comprehensive_location_analysis(lat=input_lat, lon=input_lon)

    if analysis_report["status"] == "success":
        analysis_data = analysis_report["data"]
        
        print("\nLOCATION ANALYSIS REPORT")
        print("-" * 50)
        print(f"Location: {analysis_data['identified_location']}")
        
        # Weather section
        weather_info = analysis_data.get("weather_analysis", {}).get("data", {})
        if weather_info:
            print("\nWEATHER CONDITIONS")
            print(f"Temperature: {weather_info['current_conditions']['temperature_c']}°C")
            print(f"Weather: {weather_info['current_conditions']['weather_description']}")
            print(f"Risk Level: {weather_info['risk_assessment']['weather_risk_level']}")
        
        # Flood risk section
        flood_info = analysis_data.get("flood_risk_analysis", {}).get("data", {})
        if flood_info:
            print("\nFLOOD RISK ASSESSMENT")
            print(f"Risk Level: {flood_info['overall_risk_level']} (Confidence: {flood_info['confidence']})")
            print(f"Monsoon Impact: {flood_info['monsoon_vulnerability']}")
        
        # Landmarks section
        landmarks_info = analysis_data.get("popular_landmarks_analysis", {}).get("data", {})
        if landmarks_info and landmarks_info['closest_landmarks']:
            print("\nNEARBY LANDMARKS")
            for landmark in landmarks_info['closest_landmarks'][:3]:
                print(f"- {landmark['name']} ({landmark['distance_km']} km)")
    else:
        print(f"Analysis failed: {analysis_report['error']}")