from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from parser import parse_address
from mainaug import IndiaAddressAugmentor
from extra import LocationAnalyzer
import traceback

app = Flask(__name__)
CORS(app)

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

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze_address():
    try:
        data = request.get_json()
        address = data.get('address', '').strip()
        
        if not address:
            return jsonify({'error': 'Please provide a valid address'}), 400
        
        # Step 1: Parse address
        parsed = parse_address(address)
        confidences = parsed.pop('__confidences__', {})
        
        # Step 2: Convert to entities format
        entities = convert_to_entities(parsed)
        
        # Step 3: Process with augmentation
        augmentor = IndiaAddressAugmentor()
        result = augmentor.augment_address(entities)
        
        # Step 4: Extended analysis if coordinates available
        extended_analysis = None
        coordinates = None
        
        location = result.get('ExactLocation')
        if isinstance(location, dict):
            coordinates = (location['latitude'], location['longitude'])
            
            analyzer = LocationAnalyzer()
            extended_analysis = analyzer.comprehensive_location_analysis(coordinates[0], coordinates[1])
        
        # Prepare response
        response = {
            'parsed_components': parsed,
            'confidences': confidences,
            'entities': entities,
            'location_data': result,
            'extended_analysis': extended_analysis
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"Error processing address: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': 'An error occurred while processing the address'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001) 