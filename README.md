# Indian Address Analyzer - Web UI

A modern web interface for analyzing Indian addresses with detailed location insights, weather data, and flood risk assessment.

## Features

- 🔍 **Address Parsing**: Extract components like house number, locality, district, state, and pincode
- 📍 **Location Analysis**: Get coordinates, nearest post office, and police station
- 🌤️ **Weather Information**: Current weather conditions and risk assessment
- 🌊 **Flood Risk Assessment**: Evaluate flood vulnerability based on location
- 🏛️ **Nearby Landmarks**: Discover popular places and area features

## Setup

### Prerequisites

- Python 3.7+
- spaCy English model

### Installation

1. **Install Python dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Install spaCy English model:**
   ```bash
   python -m spacy download en_core_web_sm
   ```

3. **Note**: The application requires a `pincode_IN.json` file for Indian pincode data. Make sure this file is available in the correct path as referenced in `parser.py`.

## Running the Application

1. **Start the Flask server:**
   ```bash
   cd backend
   python app.py
   ```

2. **Open your browser and navigate to:**
   ```
   http://localhost:5000
   ```

## Usage

1. Enter an Indian address in the input field
2. Click "Analyze Address" or press Enter
3. View the detailed analysis results including:
   - Parsed address components with confidence scores
   - Location coordinates and nearby services
   - Weather conditions and risk assessment
   - Flood risk evaluation
   - Nearby landmarks and area features

## Example Addresses

Try these sample addresses:
- `123 Main Street, Mumbai, Maharashtra 400001`
- `456 Park Avenue, Delhi, Delhi 110001`
- `789 Lake Road, Bangalore, Karnataka 560001`

## Technical Details

- **Backend**: Flask API with CORS support
- **Frontend**: Modern HTML5, CSS3, and vanilla JavaScript
- **Address Parsing**: Custom regex patterns and spaCy NLP
- **Location Services**: OpenStreetMap Nominatim API
- **Weather Data**: Open-Meteo API
- **Flood Risk**: Historical data and elevation analysis

## File Structure

```
cognida/
├── backend/
│   ├── app.py              # Flask web application
│   ├── main.py             # Original CLI application
│   ├── parser.py           # Address parsing logic
│   ├── mainaug.py          # Location augmentation
│   ├── extra.py            # Extended analysis
│   ├── requirements.txt    # Python dependencies
│   └── templates/
│       └── index.html      # Web UI template
└── README.md
```

## API Endpoints

- `GET /` - Web interface
- `POST /api/analyze` - Analyze address (JSON payload: `{"address": "..."}`)

## Troubleshooting

- **spaCy model not found**: Run `python -m spacy download en_core_web_sm`
- **Missing pincode data**: Ensure `pincode_IN.json` is in the correct location
- **API errors**: Check internet connection for external API calls 