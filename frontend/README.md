# Frontend - Indian Address Analyzer

This directory contains the frontend components for the Indian Address Analyzer web application.

## Structure

The main web interface is served from the Flask backend at `backend/templates/index.html`, which provides:

- **Modern, responsive design** with gradient backgrounds and card-based layout
- **Real-time address analysis** with loading states and error handling
- **Comprehensive results display** including:
  - Parsed address components with confidence scores
  - Location coordinates and nearby services
  - Weather conditions and risk assessment
  - Flood risk evaluation
  - Nearby landmarks and area features

## Features

### Design
- Clean, modern UI with gradient backgrounds
- Responsive design that works on desktop and mobile
- Smooth animations and hover effects
- Professional color scheme with blue gradients

### Functionality
- Single-page application with dynamic content loading
- Real-time API communication with the Flask backend
- Comprehensive error handling and user feedback
- Loading states with animated spinners

### Results Display
- **Address Components**: House number, building name, locality, district, state, pincode
- **Location Data**: Coordinates, nearest post office, police station
- **Weather Analysis**: Temperature, humidity, conditions, risk assessment
- **Flood Risk**: Overall risk level, confidence, monsoon vulnerability
- **Landmarks**: Nearby popular places and area features

## Usage

The frontend is automatically served when you run the Flask application:

```bash
cd backend
python app.py
```

Then open `http://localhost:5000` in your browser.

## Technologies Used

- **HTML5**: Semantic markup and modern features
- **CSS3**: Flexbox, Grid, gradients, animations, responsive design
- **Vanilla JavaScript**: ES6+ features, async/await, fetch API
- **No frameworks**: Lightweight and fast loading

## Customization

The UI can be easily customized by modifying:
- Colors and gradients in the CSS
- Layout and spacing
- Icons and visual elements
- JavaScript functionality for data display 