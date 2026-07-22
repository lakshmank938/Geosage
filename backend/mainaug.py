import requests
import urllib.parse
import math
import time
import json
from typing import Dict, List, Optional, Tuple, Union

class IndiaAddressAugmentor:
    def __init__(self):
        # Working API endpoints
        self.postal_apis = [
            "https://api.postalpincode.in/pincode",  # Primary
            "http://www.postalpincode.in/api/pincode",  # Backup
            "https://api.zippopotam.us/in"  # International backup
        ]
        
        self.nominatim_base = "https://nominatim.openstreetmap.org/search"
        self.overpass_api = "https://overpass-api.de/api/interpreter"
        
        # Headers for respectful API usage
        self.headers = {
            "User-Agent": "IndiaAddressAugmentor/3.0 (address-verification)"
        }
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points using Haversine formula"""
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (math.sin(delta_lat/2)**2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def build_full_address(self, entities: Dict) -> str:
        """Build complete address from all available components"""
        components = []
        
        # Add components in logical order
        address_fields = [
            "HOUSE_NO", "BUILDING_NAME", "WARD", "STREET", 
            "LOCALITY", "TALUK", "DISTRICT", "STATE"
        ]
        
        for field in address_fields:
            value = entities.get(field, "").strip()
            if value:
                components.append(value)
        
        # Add pincode if available
        pincode = entities.get("PINCODE", "").strip()
        if pincode:
            components.append(pincode)
        
        components.append("India")
        return ', '.join(components)
    
    def get_exact_coordinates(self, entities: Dict) -> Tuple[Optional[float], Optional[float], str]:
        """Get exact coordinates using complete address with fallback strategies"""
        strategies = [
            # Strategy 1: Complete address
            self.build_full_address(entities),
            
            # Strategy 2: Essential components only
            ', '.join([
                entities.get("LOCALITY", ""),
                entities.get("DISTRICT", ""),
                entities.get("STATE", ""),
                entities.get("PINCODE", ""),
                "India"
            ]).replace(", ,", ",").strip(", "),
            
            # Strategy 3: Pincode + District + State
            ', '.join([
                entities.get("DISTRICT", ""),
                entities.get("STATE", ""),
                entities.get("PINCODE", ""),
                "India"
            ]).replace(", ,", ",").strip(", "),
            
            # Strategy 4: Just pincode
            f"{entities.get('PINCODE', '')}, India" if entities.get('PINCODE') else None
        ]
        
        for i, address in enumerate(strategies):
            if not address or address == ", India":
                continue
                
            try:
                print(f"Geocoding Strategy {i+1}: {address}")
                encoded_address = urllib.parse.quote(address)
                url = f"{self.nominatim_base}?q={encoded_address}&format=json&limit=1&countrycodes=in&addressdetails=1"
                
                time.sleep(1)  # Respectful delay
                response = requests.get(url, headers=self.headers, timeout=15)
                response.raise_for_status()
                results = response.json()
                
                if results and len(results) > 0:
                    result = results[0]
                    lat, lon = float(result['lat']), float(result['lon'])
                    display_name = result.get('display_name', address)
                    print(f"✅ Coordinates found: {lat:.6f}, {lon:.6f}")
                    return lat, lon, display_name
                    
            except Exception as e:
                print(f"Strategy {i+1} failed: {e}")
                continue
        
        print("❌ All geocoding strategies failed")
        return None, None, "Geocoding failed"
    
    def get_post_office_details(self, entities: Dict, user_lat: Optional[float] = None, user_lon: Optional[float] = None) -> Dict:
        """Get nearest post office with details using multiple APIs"""
        pincode = entities.get("PINCODE", "").strip()
        
        if not pincode:
            return {"status": "No pincode provided", "data": None}
        
        # Try multiple postal APIs
        for api_base in self.postal_apis:
            try:
                if "zippopotam" in api_base:
                    url = f"{api_base}/{pincode}"
                else:
                    url = f"{api_base}/{pincode}"
                
                print(f"Trying postal API: {url}")
                response = requests.get(url, timeout=10, headers=self.headers)
                response.raise_for_status()
                data = response.json()
                
                post_offices = []
                
                # Handle different API response formats
                if isinstance(data, list) and len(data) > 0:
                    # postalpincode.in format
                    if data[0].get('Status') == 'Success':
                        raw_offices = data[0].get('PostOffice', [])
                        for office in raw_offices:
                            post_offices.append({
                                'name': office.get('Name', 'Unknown'),
                                'branch_type': office.get('BranchType', 'Unknown'),
                                'delivery_status': office.get('DeliveryStatus', 'Unknown'),
                                'circle': office.get('Circle', 'Unknown'),
                                'district': office.get('District', 'Unknown'),
                                'division': office.get('Division', 'Unknown'),
                                'region': office.get('Region', 'Unknown'),
                                'state': office.get('State', 'Unknown'),
                                'country': office.get('Country', 'India'),
                                'pincode': pincode
                            })
                            
                elif isinstance(data, dict) and 'places' in data:
                    # zippopotam format
                    for place in data['places']:
                        post_offices.append({
                            'name': place.get('place name', 'Unknown'),
                            'branch_type': 'Unknown',
                            'delivery_status': 'Unknown',
                            'circle': 'Unknown',
                            'district': data.get('state', 'Unknown'),
                            'division': 'Unknown',
                            'region': 'Unknown',
                            'state': data.get('state', 'Unknown'),
                            'country': data.get('country', 'India'),
                            'pincode': pincode
                        })
                
                if post_offices:
                    # Find best matching post office
                    best_office = self.find_best_post_office(
                        post_offices, 
                        entities.get("LOCALITY", ""),
                        entities.get("DISTRICT", ""),
                        entities.get("TALUK", "")
                    )
                    
                    # Add distance if coordinates available
                    if user_lat and user_lon and best_office:
                        # Try to geocode the post office location
                        po_address = f"{best_office['name']}, {best_office['district']}, {best_office['state']}, {pincode}, India"
                        po_lat, po_lon, _ = self.get_exact_coordinates({'LOCALITY': best_office['name'], 'DISTRICT': best_office['district'], 'STATE': best_office['state'], 'PINCODE': pincode})
                        
                        if po_lat and po_lon:
                            distance = self.calculate_distance(user_lat, user_lon, po_lat, po_lon)
                            best_office['distance_km'] = round(distance, 2)
                        else:
                            best_office['distance_km'] = "Unable to calculate"
                    
                    return {"status": "success", "data": best_office}
                    
            except Exception as e:
                print(f"Postal API {api_base} failed: {e}")
                continue
        
        return {"status": "All postal APIs failed", "data": None}
    
    def find_best_post_office(self, post_offices: List[Dict], locality: str, district: str, taluk: str) -> Dict:
        """Find the most relevant post office based on locality, taluk, and district match"""
        if not post_offices:
            return None
        
        locality_lower = locality.lower()
        district_lower = district.lower()
        taluk_lower = taluk.lower()
        
        # Priority 1: Match locality
        for po in post_offices:
            po_name = po.get('name', '').lower()
            if locality_lower and locality_lower in po_name:
                return po
        
        # Priority 2: Match taluk
        for po in post_offices:
            po_name = po.get('name', '').lower()
            if taluk_lower and taluk_lower in po_name:
                return po
        
        # Priority 3: Match district
        for po in post_offices:
            po_district = po.get('district', '').lower()
            if district_lower and district_lower in po_district:
                return po
        
        # Priority 4: Delivery status preference (Delivery > Non-Delivery)
        delivery_offices = [po for po in post_offices if po.get('delivery_status', '').lower() == 'delivery']
        if delivery_offices:
            return delivery_offices[0]
        
        # Default: Return first office
        return post_offices[0]
    
    def is_valid_police_station_name(self, name: str, tags: Dict) -> bool:
        """Validate if the name actually represents a police station"""
        name_lower = name.lower().strip()
        
        # Definite police station indicators
        police_keywords = [
            'police station', 'police', 'thana', 'ps ', ' ps', 'police chowki', 
            'police post', 'police outpost', 'traffic police', 'police headquarters',
            'police commissionerate', 'city police', 'rural police', 'police control room'
        ]
        
        # Check if name contains police-related keywords
        has_police_keyword = any(keyword in name_lower for keyword in police_keywords)
        
        # Invalid indicators (things that are definitely NOT police stations)
        invalid_keywords = [
            'auto', 'taxi', 'prepaid', 'service', 'shop', 'store', 'market', 'hotel',
            'restaurant', 'cafe', 'hospital', 'clinic', 'school', 'college', 'bank',
            'atm', 'petrol', 'fuel', 'garage', 'repair', 'medical', 'pharmacy',
            'temple', 'mosque', 'church', 'park', 'garden', 'mall', 'cinema',
            'theatre', 'bus', 'metro', 'railway', 'airport', 'office complex'
        ]
        
        # Check if name contains invalid keywords
        has_invalid_keyword = any(keyword in name_lower for keyword in invalid_keywords)
        
        # Additional validation using tags (only police-related operators)
        operator = tags.get('operator', '').lower()
        police_operators = ['police', 'state police', 'city police', 'traffic police']
        has_police_operator = any(op in operator for op in police_operators) if operator else False
        
        # Final validation logic
        if has_invalid_keyword:
            return False
        
        if has_police_keyword or has_police_operator:
            return True
        
        # If no clear indicators, be conservative and reject
        return False

    def get_nearest_police_station(self, lat: float, lon: float, search_context: Dict) -> Optional[Dict]:
        """Get nearest VALIDATED police station with strict filtering"""
        # Increase search radius for better coverage
        radius = 20000  # 20km radius for better coverage
        
        query = f"""
        [out:json][timeout:35];
        (
          node(around:{radius},{lat},{lon})["amenity"="police"]["name"];
          way(around:{radius},{lat},{lon})["amenity"="police"]["name"];
          relation(around:{radius},{lat},{lon})["amenity"="police"]["name"];
        );
        out center meta;
        """
        
        try:
            print(f"Searching for valid police stations within {radius/1000}km")
            response = requests.post(
                self.overpass_api,
                data={'data': query},
                timeout=40,
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            valid_stations = []
            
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
                    
                    # Basic name validation
                    if not name or len(name) < 3:
                        continue
                    
                    # Validate if this is actually a police station
                    if not self.is_valid_police_station_name(name, tags):
                        continue
                    
                    # Calculate distance
                    distance = self.calculate_distance(lat, lon, elem_lat, elem_lon)
                    
                    # Get additional details
                    station_data = {
                        'name': name,
                        'distance_km': round(distance, 2),
                        'phone': tags.get('phone', tags.get('contact:phone', '')),
                        'operator': tags.get('operator', ''),
                        'address_components': {},
                        'osm_id': element.get('id', ''),
                        'confidence': 'high' if any(keyword in name.lower() for keyword in ['police station', 'thana', 'ps ']) else 'medium'
                    }
                    
                    # Extract address components
                    for addr_key in ['addr:housenumber', 'addr:street', 'addr:locality', 
                                   'addr:city', 'addr:district', 'addr:state', 'addr:postcode']:
                        if tags.get(addr_key):
                            clean_key = addr_key.replace('addr:', '')
                            station_data['address_components'][clean_key] = tags[addr_key]
                    
                    valid_stations.append(station_data)
                    
                except Exception as e:
                    continue
            
            if valid_stations:
                # Sort by distance and return nearest
                valid_stations.sort(key=lambda x: x['distance_km'])
                nearest = valid_stations[0]
                print(f"✅ Found nearest police station: {nearest['name']} at {nearest['distance_km']}km")
                return nearest
            else:
                print("❌ No valid police stations found")
                return None
                
        except Exception as e:
            print(f"Police station search failed: {e}")
            return None
    
    def augment_address(self, entities: Dict) -> Dict:
        """Main method to augment Indian address with comprehensive information"""
        print("🇮🇳 Starting India Address Augmentation")
        print("=" * 60)
        
        # Print input
        print("📝 Input Components:")
        for key, value in entities.items():
            if value and str(value).strip():
                print(f"   {key}: {value}")
        print()
        
        # 1. Get exact coordinates
        print("🎯 Step 1: Finding exact location...")
        lat, lon, geocoded_address = self.get_exact_coordinates(entities)
        
        # 2. Get post office details
        print("\n📮 Step 2: Finding nearest post office...")
        post_office_result = self.get_post_office_details(entities, lat, lon)
        
        # 3. Get police station details
        print("\n🚔 Step 3: Finding nearest police station...")
        police_station = None
        if lat and lon:
            police_station = self.get_nearest_police_station(lat, lon, entities)
        else:
            print("❌ Cannot search police stations without coordinates")
        
        # 4. Compile results
        print("\n📊 Step 4: Compiling results...")
        
        # Coordinates info
        location_info = "Location not found"
        if lat and lon:
            location_info = {
                "latitude": lat,
                "longitude": lon,
                "geocoded_address": geocoded_address,
                "accuracy": "high" if len([v for v in entities.values() if v and str(v).strip()]) >= 4 else "medium"
            }
        
        # Post office info
        post_office_info = "Post office not found"
        if post_office_result["status"] == "success" and post_office_result["data"]:
            post_office_info = post_office_result["data"]
        
        # Police station info
        police_station_info = "Police station not found"
        if police_station:
            police_station_info = police_station
        
        # Final result
        result = {
            "ExactLocation": location_info,
            "NearestPostOffice": post_office_info,
            "NearestPoliceStation": police_station_info,
            "ProcessingSummary": {
                "location_found": bool(lat and lon),
                "post_office_found": post_office_result["status"] == "success",
                "police_station_found": bool(police_station),
                "input_completeness": len([v for v in entities.values() if v and str(v).strip()]),
                "processed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "pincode_used": entities.get("PINCODE", "Not provided"),
                "state_covered": entities.get("STATE", "Not specified")
            }
        }
        
        return result

# Usage and testing
def test_comprehensive_augmentation():
    """Test the system with various Indian address formats"""
    augmentor = IndiaAddressAugmentor()
    
    test_cases = [
        {
            "name": "Complete Hyderabad Address",
            "entities": {
                "HOUSE_NO": "9-123",
                "BUILDING_NAME": "Lakshmi Residency",
                "STREET": "Lakshmi Nagar Main Road",
                "WARD": "Ward 15",
                "LOCALITY": "Madhapur",
                "TALUK": "Serilingampally",
                "DISTRICT": "Rangareddy",
                "STATE": "Telangana",
                "PINCODE": "500081"
            }
        },
        {
            "name": "Mumbai Address",
            "entities": {
                "HOUSE_NO": "301",
                "BUILDING_NAME": "Sunset Apartments",
                "LOCALITY": "Andheri West",
                "DISTRICT": "Mumbai",
                "STATE": "Maharashtra",
                "PINCODE": "400053"
            }
        },
        {
            "name": "Minimal Bangalore Address",
            "entities": {
                "LOCALITY": "Koramangala",
                "DISTRICT": "Bangalore",
                "STATE": "Karnataka",
                "PINCODE": "560034"
            }
        },
        {
            "name": "Delhi Address",
            "entities": {
                "LOCALITY": "Connaught Place",
                "DISTRICT": "New Delhi",
                "STATE": "Delhi",
                "PINCODE": "110001"
            }
        }
    ]
    
    print("🧪 TESTING COMPREHENSIVE INDIA ADDRESS AUGMENTATION")
    print("=" * 80)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🏢 Test Case {i}: {test_case['name']}")
        print("-" * 50)
        
        try:
            result = augmentor.augment_address(test_case['entities'])
            
            # Display results
            print(f"\n✅ RESULTS for {test_case['name']}:")
            print("-" * 30)
            
            # Location
            if result['ExactLocation'] != "Location not found":
                loc = result['ExactLocation']
                print(f"📍 Location: {loc['latitude']:.4f}, {loc['longitude']:.4f}")
                print(f"   Address: {loc['geocoded_address'][:80]}...")
            else:
                print("📍 Location: Not found")
            
            # Post Office
            if result['NearestPostOffice'] != "Post office not found":
                po = result['NearestPostOffice']
                distance_info = f" ({po['distance_km']}km)" if po.get('distance_km') != "Unable to calculate" else ""
                print(f"📮 Post Office: {po['name']}{distance_info}")
                print(f"   Type: {po['branch_type']}, Status: {po['delivery_status']}")
            else:
                print("📮 Post Office: Not found")
            
            # Police Station
            if result['NearestPoliceStation'] != "Police station not found":
                ps = result['NearestPoliceStation']
                print(f"🚔 Police Station: {ps['name']} ({ps['distance_km']}km)")
                if ps.get('phone'):
                    print(f"   Phone: {ps['phone']}")
            else:
                print("🚔 Police Station: Not found")
            
            # Summary
            summary = result['ProcessingSummary']
            success_count = sum([summary['location_found'], summary['post_office_found'], summary['police_station_found']])
            print(f"\n📊 Success Rate: {success_count}/3 components found")
            
        except Exception as e:
            print(f"❌ Error in test case: {e}")
            import traceback
            traceback.print_exc()
        
        print("=" * 80)

if __name__ == "__main__":
    test_comprehensive_augmentation()