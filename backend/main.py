from parser import parse_address
from mainaug import IndiaAddressAugmentor
from extra import LocationAnalyzer

def convert_to_entities(components):
    """Convert parsed components to entities format"""
    entities = {
        "HOUSE_NO": components.get("house_number"),
        "BUILDING_NAME": components.get("building_name"),
        "LOCALITY": None,
        "DISTRICT": components.get("district"),
        "STATE": components.get("state"),
        "PINCODE": components.get("pincode")
    }
    
    # Handle locality which might be a list
    localities = components.get("locality", [])
    if localities and isinstance(localities, list):
        entities["LOCALITY"] = localities[0]  # Take the first locality
    elif localities:
        entities["LOCALITY"] = localities

    # Remove None values
    return {k: v for k, v in entities.items() if v is not None}

def process_address():
    print("Enter an address to process (or 'quit' to exit):")
    while True:
        address = input("\nAddress: ").strip()
        if address.lower() in ('quit', 'exit', 'q'):
            break
            
        if not address:
            print("Please enter a valid address")
            continue
            
        # Step 1: Parse address using regex.py
        print("\n=== Address Component Extraction ===")
        parsed = parse_address(address)
        confidences = parsed.pop('__confidences__', {})
        
        # Display extracted components with confidence
        for key, value in parsed.items():
            if value:
                conf = confidences.get(key, "N/A")
                if isinstance(value, list):
                    for idx, item in enumerate(value, 1):
                        print(f"{key.title():<15}[{idx}]: {item} (Confidence: {conf})")
                else:
                    print(f"{key.title():<15}: {value} (Confidence: {conf})")
        
        # Step 2: Convert to entities format
        entities = convert_to_entities(parsed)
        
        # Step 3: Process with mainaug.py
        print("\n=== Location and Services Information ===")
        augmentor = IndiaAddressAugmentor()
        result = augmentor.augment_address(entities)
        
        # Display base results
        print("\nBase Results:")
        print("-" * 50)
        
        # Location
        location = result['ExactLocation']
        coordinates = None
        if isinstance(location, dict):
            coordinates = (location['latitude'], location['longitude'])
            print(f"📍 Coordinates: {location['latitude']:.6f}, {location['longitude']:.6f}")
            print(f"   Accuracy: {location['accuracy']}")
        else:
            print("📍 Location: Not found")
        
        # Post Office and Police Station info
        post_office = result['NearestPostOffice']
        if isinstance(post_office, dict):
            print(f"\n📮 Nearest Post Office: {post_office['name']}")
            if 'distance_km' in post_office:
                print(f"   Distance: {post_office['distance_km']} km")
            if 'delivery_status' in post_office:
                print(f"   Status: {post_office['delivery_status']}")
            if 'branch_type' in post_office:
                print(f"   Type: {post_office['branch_type']}")
        else:
            print("\n📮 Post Office: Not found")
        
        police = result['NearestPoliceStation']
        if isinstance(police, dict):
            print(f"\n🚔 Nearest Police Station: {police['name']}")
            print(f"   Distance: {police['distance_km']} km")
            if police.get('phone'):
                print(f"   Phone: {police['phone']}")
            if police.get('confidence'):
                print(f"   Confidence: {police['confidence']}")
        else:
            print("\n🚔 Police Station: Not found")

        # Step 4: Extended Location Analysis (if coordinates available)
        if coordinates:
            print("\n=== Extended Location Analysis ===")
            analyzer = LocationAnalyzer()
            analysis = analyzer.comprehensive_location_analysis(coordinates[0], coordinates[1])
            
            if analysis["status"] == "success":
                data = analysis["data"]
                
                # Display Weather Information
                if "weather_analysis" in data and data["weather_analysis"]["status"] == "success":
                    weather = data["weather_analysis"]["data"]
                    print("\n🌤️ Weather Conditions:")
                    print("-" * 30)
                    current = weather["current_conditions"]
                    print(f"Temperature: {current['temperature_c']}°C")
                    print(f"Feels Like: {current['feels_like_c']}°C")
                    print(f"Weather: {current['weather_description']}")
                    print(f"Humidity: {current['humidity_percent']}%")
                    if weather["risk_assessment"]["risk_factors"]:
                        print("Risk Factors:", ", ".join(weather["risk_assessment"]["risk_factors"]))
                
                # Display Flood Risk Information
                if "flood_risk_analysis" in data and data["flood_risk_analysis"]["status"] == "success":
                    flood = data["flood_risk_analysis"]["data"]
                    print("\n🌊 Flood Risk Assessment:")
                    print("-" * 30)
                    print(f"Overall Risk: {flood['overall_risk_level']}")
                    print(f"Confidence: {flood['confidence']}")
                    print(f"Monsoon Impact: {flood['monsoon_vulnerability']}")
                    if flood['risk_factors']:
                        print("Risk Factors:", ", ".join(flood['risk_factors'][:3]))
                
                # Display Nearby Landmarks
                if "popular_landmarks_analysis" in data and data["popular_landmarks_analysis"]["status"] == "success":
                    landmarks = data["popular_landmarks_analysis"]["data"]
                    if landmarks.get("closest_landmarks"):
                        print("\n🏛️ Notable Nearby Places:")
                        print("-" * 30)
                        for landmark in landmarks["closest_landmarks"][:3]:
                            print(f"- {landmark['name']} ({landmark['distance_km']} km)")
                        if landmarks.get("notable_features"):
                            print("\nArea Features:", ", ".join(landmarks["notable_features"][:2]))
            else:
                print("\n⚠️ Extended location analysis failed")
        
        print("\nEnter another address or 'quit' to exit")

if __name__ == "__main__":
    process_address()
