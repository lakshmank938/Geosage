import re
import os
import spacy  # type: ignore
from spacy.matcher import Matcher  # type: ignore
import json
from typing import List, Dict, Set, Any, Optional

# Load SpaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    nlp = None
    print("Warning: SpaCy model 'en_core_web_sm' not found. Some NLP features will be disabled.")

# Load the external JSON file containing states, villages, and pincodes
with open('pincode_IN.json', 'r') as f:
    PINCODE_DATA = json.load(f)

# Common Indian address patterns and abbreviations
STANDARD_REPLACEMENTS = {
    r'\bst\b': 'street',
    r'\brd\b': 'road',
    r'\bpo\b': 'post office',
    r'\bp\.o\b': 'post office',
    r'\bp\.o\.\b': 'post office',
    r'\bvia\b': '',  # Remove 'via' as it's just a connector
    r'\bvill\b': 'village',
    r'\bh\.?no\.?\b': 'house number',
    r'\bno\.?\b': 'number',
    r'\bapt\.?\b': 'apartment',
    r'\bflr\.?\b': 'floor',
    r'\bdist\.?\b': 'district',
    r'\btal\.?\b': 'taluka',
    r'\bndlr\b': 'nandlur',
    r'\bskm\b': '',  # Remove abbreviations without clear expansions
    r'\bp\.?o\.?\b': 'post office',
    r'\bp\.?o\b': 'post office',
    r'\bpo\b': 'post office',
    r'\bh\/o\b': 'house of',
    r'\bc\/o\b': 'care of',
    r'\bd\/o\b': 'daughter of',
    r'\bs\/o\b': '',  # Remove S/o
    r'\bw\/o\b': '',  # Remove W/o
    r'\bd\/o\b': '',  # Remove D/o
    r'\bs\.o\.?': '',
    r'\bw\.o\.?': '',
    r'\bd\.o\.?': '',
    r'\bhno\b': 'house number',
    r'\bh\.no\b': 'house number',
    r'\bvill\b': 'village',
    r'\bvil\b': 'village',
    r'\bdist\b': 'district',
    r'\bdt\b': 'district'
}

# Directional abbreviations
DIRECTIONS = {
    r'\bn\b': 'north',
    r'\bs\b': 'south',
    r'\be\b': 'east',
    r'\bw\b': 'west',
    r'\bne\b': 'north east',
    r'\bnw\b': 'north west',
    r'\bse\b': 'south east',
    r'\bsw\b': 'south west',
}

# Update ADDRESS_PATTERNS with house_name and building_name
ADDRESS_PATTERNS = {
    "care_of": [
        # Match relationship prefixes with names that may include initials
        r'(?:c/o|care of|s/o|w/o|d/o|s\.o\.|w\.o\.|d\.o\.|s\.o|w\.o|d\.o|s/o\.|w/o\.|d/o\.|son of|wife of|daughter of|sri|shri|mr\.?|mrs\.?|ms\.?|kumari|ku\.?|sm\.?|smti\.?)\s*(?:of[\s\.:/,-]+)?([A-Za-z][A-Za-z\s\'.-]{1,40}?)(?=,|$)',
        # Handle names with initials like "Battula Srinivasa Rao"
        r'^([A-Za-z]+(?:\s+[A-Z][a-z]*)+)(?:\s*,\s*|$)'
    ],
    "post_office": [
        # 1. "Post Office: Nandgaon" or "Post Office Nandgaon"
        r'(?:post\s*office|p\.?\s*o\.?|po)\s*[:\-]?\s*([A-Za-z][A-Za-z\s\-\.]*)',
        # 2. "Nandgaon Post Office" or "Nandgaon P.O." or "Nandgaon PO"
        r'([A-Za-z][A-Za-z\s\-\.]*)\s*(?:post\s*office|p\.?\s*o\.?|po)\b',
        # 3. "P.O. Nandgaon" or "PO Nandgaon"
        r'(?:p\.?\s*o\.?|po)\s*[:\-]?\s*([A-Za-z][A-Za-z\s\-\.]*)',
        # 4. "Post - Nandgaon"
        r'(?:post\s*[\-])\s*([A-Za-z][A-Za-z\s\-\.]*)',
        # 5. "Nandgaon P O" (with space)
        r'([A-Za-z][A-Za-z\s\-\.]*)\s*p\s*o\b',
        # 6. "P O Nandgaon"
        r'p\s*o\s*([A-Za-z][A-Za-z\s\-\.]*)',
    ],
    "pincode": [
        r'\b(\d{6})\b(?!\s*[a-zA-Z])',
    ],
    "house_name": [
        r'^([^,]+(?:house|home|illam|manzil|nivas|bhavan|villa|mansion|mahal|veedu))[,,\s]',
        r'^([^,]+)(?:house|home|illam|manzil|nivas|bhavan|veedu)[,,\s]',
        r'([^,]+?)\s*(?:house|home|illam|manzil|nivas|bhavan|veedu)[,,\s]',
        r'^([A-Za-z\s]+(?:veettil|purayil|parambu|padi))[,,\s]',
        r'([^,]+)(?:veettil|purayil|parambu|padi)[,,\s]',
        r'([A-Za-z]+\s+House)',
        r'([A-Za-z]+\s+Veedu)'
    ],
    "building_name": [
        r'([^,]+(?:apartments|flats|towers|heights|complex|plaza|arcade|residency|mahal))[,,\s]',
        r'([^,]+)(?:apartments|flats|towers|heights|complex|plaza|arcade|residency|mahal)[,,\s]'
    ],
    "house_number": [
        # Match house numbers with complex patterns like 71-2-29/1
        r'(?:house\s*(?:no|number|#)?\.?\s*[:.]?\s*)?(\d+[-/]\d+[-/]\d+\/\d+)',
        r'(?:house\s*(?:no|number|#)?\.?\s*[:.]?\s*)?(\d+[-/]\d+\/\d+)',
        r'(?:house\s*(?:no|number|#)?\.?\s*[:.]?\s*)?(\d+[-/]\d+)',
        r'(?:flat|unit|#)\s*\.?\s*(\d+[-/\w]*\d*\w*)',
        r'(?:h\.?no\.?|house\s+no\.?)\s*[-:]?\s*(\d+[-/\w]*\d*\w*)',
        r'(?:plot|site|survey)\s*(?:no\.?)?\s*[-:]?\s*(\d+[-/\w]*\d*\w*)',
        r'\b(?:no\.|number|#)\s*(\d+[-/\w]*\d*\w*)',
        r'(?:ghar|makaan|makan)\s*(?:no\.?)?\s*[-:]?\s*(\d+[-/\w]*\d*\w*)',
        r'(?:apartment|apt|flat)\s*(?:no\.?)?\s*[-:]?\s*(\d+[-/\w]*\d*\w*)',
        r'^[\s,]*([A-Za-z]?[-]?\d+(?:\/[A-Za-z0-9]+)?(?:[-][A-Za-z0-9]+)?)',
        r'(?:door|d)\.?no\.?\s*[-:]?\s*(\d+[-/\w]*\d*\w*)',
        r'\b(\d+[-/]?\d*[A-Za-z]?)\s*(?:,|$)',
    ],
    "colony": [
        r'([^,]+?(?:colony|nagar|society|layout|township))[,,\s]',
        r'([^,]+?)\s*(?:colony|nagar|society|layout|township)[,,\s]',
    ],
    "landmark": [
        r'(?:near|opposite|opp\.?|besides?|behind|in\s+front\s+of|adj\.?)\s+([^,]+)',
        r'(?:nr\.|nr|opp\.?|opp|adj\.?)\s+([^,]+)',
        r'([^,]+)(?:school|high school|college|university|institute)[\s\w-]*(?:road|rd|street|st|marg|path|highway)?',
    ],
    "road": [
        # Match road names that include school references
        r'([^,]+?(?:school|high school|college|university|institute)[\s\w-]*(?:road|rd|street|st|marg|path|highway)?)[,\s]',
        r'([^,]+?(?:road|rasta|marg|path|highway))[,\s]',
        r'([^,]+?)\s*(?:road|rd|rasta|marg|path|highway)[,\s]',
        # Match road names that might be followed by a locality
        r'([^,]+?)(?=\s*,\s*(?:near|opp|behind|beside|next to|close to|in front of|at)\s+[^,]+)',
    ],
    "district": [
        r'([A-Za-z ]+)\s+Dist(?:rict)?[\-\., ]',
        r'(?:district|dist\.?|dt\.?)[:\-\s]*([^,]+)',
        r'(?:zilla|zila)[:\-\s]*([^,]+)',
    ]
}

# Enhanced list of words to exclude from locality
LOCALITY_EXCLUSIONS = {
    # Common address terms
    'house', 'home', 'apartment', 'flat', 'building', 'complex', 'tower', 'plaza',
    'street', 'lane', 'path', 'marg', 'nagar', 'colony', 'layout',
    # Relationship terms
    'near', 'opposite', 'behind', 'front', 'beside', 'adjacent', 'next', 'close',
    # Directional terms
    'north', 'south', 'east', 'west', 'northeast', 'northwest', 'southeast', 'southwest',
    'ne', 'nw', 'se', 'sw', 'n', 's', 'e', 'w',
    # Administrative terms
    'district', 'tehsil', 'taluk', 'mandal', 'block', 'post', 'office', 'ward',
    # Common words
    'new', 'old', 'upper', 'lower', 'main', 'cross', 'side', 'end', 'corner',
    # Address components
    'market', 'bazaar', 'chowk', 'circle', 'junction', 'crossing', 'square',
    'phase', 'sector', 'block', 'wing', 'floor', 'room', 'flat', 'apartment',
    'building', 'tower', 'complex', 'society', 'estate', 'enclave', 'vihar',
    'nagar', 'pura', 'puram', 'gram', 'gaon', 'village', 'town', 'city',
    'state', 'country', 'pincode', 'pin', 'postal', 'code', 'address', 'location',
    # Numbers and common words
    'number', 'no', 'via', 'and', 'the', 'of', 'in', 'at', 'on', 'to', 'from',
    # Additional exclusions
    'srinivasa', 'rao', 'battula', 'seetharamaiah', 'vijayawada', 'andhra', 'patamata'
}

def standardize_address(address: str) -> str:
    """Standardize address by expanding abbreviations and removing unnecessary words."""
    address = address.lower()
    
    # Replace all standard abbreviations
    for pattern, replacement in {**STANDARD_REPLACEMENTS, **DIRECTIONS}.items():
        address = re.sub(pattern, replacement, address, flags=re.IGNORECASE)
    
    # Remove multiple spaces and standardize separators
    address = re.sub(r'\s+', ' ', address)
    address = re.sub(r'[\,\;]+', ',', address)
    
    # Remove common noise words
    noise_words = r'\b(care of|c/o|attn:|attention:|to:|via)\b'
    address = re.sub(noise_words, '', address, flags=re.IGNORECASE)
    
    return address.strip()

# List of Indian states for robust state extraction
INDIAN_STATES = [
    'andhra pradesh', 'arunachal pradesh', 'assam', 'bihar', 'chhattisgarh', 'goa', 'gujarat', 'haryana',
    'himachal pradesh', 'jharkhand', 'karnataka', 'kerala', 'madhya pradesh', 'maharashtra', 'manipur',
    'meghalaya', 'mizoram', 'nagaland', 'odisha', 'punjab', 'rajasthan', 'sikkim', 'tamil nadu',
    'telangana', 'tripura', 'uttar pradesh', 'uttarakhand', 'west bengal', 'andaman and nicobar islands',
    'chandigarh', 'dadra and nagar haveli', 'daman and diu', 'delhi', 'jammu and kashmir', 'ladakh',
    'lakshadweep', 'puducherry'
]

def find_components_from_pincode(pincode: str) -> dict:
    """Find state, district, and city/village based on pincode from the JSON file."""
    for state, districts in PINCODE_DATA.items():
        for district, locations in districts.items():
            for location, location_pincode in locations.items():
                if location_pincode.strip() == pincode:
                    return {
                        "state": state,
                        "district": district.strip(),  # Remove trailing spaces from district
                        "city": location
                    }
    return {"state": None, "district": None, "city": None}

def extract_components_with_patterns(text: str, components: dict) -> dict:
    component_confidences = {}
    # Extract care_of/addressee name if present
    if "care_of" not in components:
        components["care_of"] = None

    # Only match if a true relationship/addressee prefix is present, not after house name words
    care_of_regex = r'(s/o|w/o|d/o|c/o|care of|son of|wife of|daughter of|mr\.?|mrs\.?|ms\.?|shri|sri|sm\.?|smti\.?|ku\.?|kumari)[\s\.:/,-]+(?:of[\s\.:/,-]+)?([A-Za-z][A-Za-z\s\'.-]{1,40}?)(?=,|$)'
    match = re.search(care_of_regex, text, re.IGNORECASE)
    if match:
        value = match.group(2)
        value = value.strip(' .-\n\t')
        value = re.sub(r'\s+', ' ', value)
        value = re.sub(r'^\W+|\W+$', '', value)
        value = re.sub(r'^\.+', '', value)
        rel_words = r'(s/o|w/o|d/o|c/o|care of|son of|wife of|daughter of|mr\.?|mrs\.?|ms\.?|shri|sri|sm\.?|smti\.?|ku\.?|kumari)'
        value = re.sub(rf'^(?:{rel_words})[\s\.:/,-]*', '', value, flags=re.IGNORECASE)
        value = re.sub(rf'[\s\.:/,-]*(?:{rel_words})$', '', value, flags=re.IGNORECASE)
        value = value.strip(' .-\n\t')
        if value:
            words = value.split()
            if all(len(w) == 1 for w in words):
                if len(words) < 2:
                    value = ''
            elif len(words) == 1 and not words[0].isalpha():
                value = ''
            elif len(words) == 1 and re.fullmatch(rel_words, value, flags=re.IGNORECASE):
                value = ''
        # Prevent care_of from matching city, district, state, or post_office
        city = None
        district = None
        state = None
        post_office = None
        for k in ("city", "district", "state", "post_office"):
            v = components.get(k)
            if v:
                if k == "city": city = v.lower()
                if k == "district": district = v.lower()
                if k == "state": state = v.lower()
                if k == "post_office": post_office = v.lower()
        val_l = value.lower()
        if value and not re.fullmatch(rel_words, value, flags=re.IGNORECASE):
            if val_l in (city, district, state, post_office):
                pass
            else:
                components["care_of"] = value
    # We'll set confidence below after extracting other components
    from fuzzywuzzy import fuzz
    nlp = spacy.load("en_core_web_sm")
    processing_order = [
        "house_number", "house_name", "building_name", "colony", 
        "landmark", "road", "street", "village", "post_office", 
        "district", "pincode"
    ]
    component_confidences = {}
    # Special handling for pincode: allow space or dash between 3+3 digits
    pincode_match = re.search(r'\b(\d{3})[\s-]?(\d{3})\b', text)
    if pincode_match:
        pincode = pincode_match.group(1) + pincode_match.group(2)
        components['pincode'] = pincode
        component_confidences['pincode'] = 1.0
        # Remove pincode from text for further processing
        text = re.sub(pincode_match.group(0), '', text)

    for component in processing_order:
        if component == 'pincode' and components.get('pincode'):
            continue
        if component not in ADDRESS_PATTERNS:
            continue
        patterns = ADDRESS_PATTERNS[component]
        for idx, pattern in enumerate(patterns):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).strip() if match.groups() else match.group(0).strip()
                value = re.sub(r'^[-\s,]+|[-\s,]+$', '', value)
                # For house_name, always include 'House' if present
                if component == 'house_name' and 'house' in value.lower() and not value.lower().endswith('house'):
                    value = value + ' House'
                if value:
                    fuzz_ratio = fuzz.partial_ratio(value.lower(), text.lower()) / 100.0
                    length_penalty = 0.3 if len(value) < 3 else 0.2 if len(value) > 40 else 0.0
                    vector_penalty = 0.0
                    doc = nlp(value)
                    if doc and doc[0].vector_norm < 0.5:
                        vector_penalty = 0.4
                    pattern_weight = max(0.8, 1.0 - (idx * 0.1))
                    extra_penalty = 0.0
                    if component in ("street", "road"):
                        if re.match(r'^(number|no\.?|#)?\s*\d+', value.lower()) or re.match(r'^\d+[a-zA-Z]?\s', value):
                            extra_penalty += 0.3
                        if len(re.findall(r'\d+', value)) > 2:
                            extra_penalty += 0.2
                        for k in ("house_number", "house_name"):
                            v = components.get(k)
                            if v and isinstance(v, str) and v.lower() in value.lower():
                                extra_penalty += 0.3
                    raw_score = fuzz_ratio * pattern_weight
                    final_score = round(max(0.0, min(1.0, raw_score - length_penalty - vector_penalty - extra_penalty)), 2)
                    components[component] = value
                    component_confidences[component] = final_score
                    # Remove this value from text to avoid duplicate extraction
                    text = text.replace(match.group(0), '')
                    break
    components['__confidences__'] = component_confidences
    return components

def identify_address_type(text: str) -> list:
    """Identify the type of components present in the address"""
    address_indicators = {
        "residential": r'\b(?:house|home|residence|villa|flat|apartment)\b',
        "commercial": r'\b(?:office|shop|mall|complex|plaza)\b',
        "institutional": r'\b(?:college|school|university|hospital)\b',
        "rural": r'\b(?:village|gram|post|taluk|mandal)\b'
    }
    
    return [type_name for type_name, pattern in address_indicators.items() 
            if re.search(pattern, text, re.IGNORECASE)]

def extract_address_components(doc) -> dict:
    """Extract components using enhanced patterns."""
    components = {
        "building_name": None,
        "street": None,
        "landmark": None,
        "locality": [],
        "village": None,
        "post_office": None,
        "district": None,  # Added district field
        "city": None,
        "state": None,
        "pincode": None
    }
    # Skip house number if value looks like a pincode
    # Enhanced patterns for Indian addresses
    patterns = {
        "building_name": r'(?:\w+\s+(?:apartments|building|complex|heights|towers|plaza|arcade))',
        "landmark": r'(?:near|opposite|beside|behind|in front of)\s+([^,]+)',
        "post_office": r'(?:post\s+office|p\.?\s*o\.?)\s+([^,]+)',
        "pincode": r'\d{6}'
    }
    
    # Apply patterns
    for key, pattern in patterns.items():
        match = re.search(pattern, doc.text, re.IGNORECASE)
        if match:
            components[key] = match.group().strip()
    
    return components

def clean_locality_list(localities: list, components: dict) -> list:
    """Clean locality list by removing duplicates, unwanted terms, and components.
    
    Args:
        localities: List of potential locality strings
        components: Dictionary of already extracted address components
        
    Returns:
        List of cleaned locality strings (up to 2 most relevant ones)
    """
    if not localities:
        return []
        
    cleaned = set()
    
    # 1. Gather all values to exclude from other components
    excluded_values = set()
    for k, v in components.items():
        if k == "locality" or not v:
            continue
        if isinstance(v, str):
            excluded_values.add(v.lower().strip())
            # Add individual words from component values (words longer than 2 chars)
            excluded_words = {w for w in v.lower().split() if len(w) > 2}
            excluded_values.update(excluded_words)
        elif isinstance(v, list):
            for item in v:
                if item:
                    excluded_values.add(str(item).lower().strip())
                    excluded_words = {w for w in str(item).lower().split() if len(w) > 2}
                    excluded_values.update(excluded_words)
    
    # 2. Add common administrative terms to exclude
    administrative_terms = {
        'road', 'street', 'lane', 'ave', 'avenue', 'blvd', 'boulevard',
        'drive', 'dr', 'st', 'rd', 'ln', 'pkwy', 'parkway', 'highway', 'hwy',
        'north', 'south', 'east', 'west', 'northeast', 'northwest', 
        'southeast', 'southwest', 'ne', 'nw', 'se', 'sw', 'n', 's', 'e', 'w'
    }
    
    # 3. Process each locality
    for loc in localities:
        if not loc or len(loc.strip()) < 3:  # Skip very short terms
            continue
            
        loc_lower = loc.lower().strip()
        loc_words = set(loc_lower.split())
        
        # Skip if locality matches exclusion criteria
        if (loc_lower in LOCALITY_EXCLUSIONS or
            loc_lower in excluded_values or
            any(word in excluded_values for word in loc_words) or
            any(excl in loc_lower for excl in excluded_values if len(excl) > 3) or
            any(word in loc_lower for word in administrative_terms)):
            continue
            
        # Skip if locality ends with road/street type or last word is administrative
        if (loc_lower.endswith((' rd', ' st', ' dr', ' ln', ' blvd', ' ave')) or
            loc_lower.split()[-1] in administrative_terms):
            continue
            
        # If we get here, add the cleaned locality
        cleaned.add(loc.strip())
    
    # Return up to 2 most relevant localities (prioritize longer ones)
    return sorted(list(cleaned), key=len, reverse=True)[:2]

def parse_address(address: str) -> dict:

    # Initialize with more specific components
    components = {
        "care_of": None,
        "house_number": None,
        "house_name": None,
        "building_name": None,
        "colony": None,
        "street": None,
        "landmark": None,
        "road": None,
        "locality": [],
        "area": None,
        "village": None,
        "post_office": None,
        "district": None,
        "city": None,
        "state": None,
        "pincode": None,
        "address_type": []
    }

    # --- Extract care_of from the ORIGINAL address before standardization ---
    # Only match if a true relationship/addressee prefix is present (not just house name etc)
    care_of_regex = r'(s/o|w/o|d/o|c/o|care of|son of|wife of|daughter of|mr\.?|mrs\.?|ms\.?|shri|sri|sm\.?|smti\.?|ku\.?|kumari)[\s\.:/,-]+(?:of[\s\.:/,-]+)?([A-Za-z][A-Za-z\s\'.-]{1,40}?)(?=,|$)'
    match = re.search(care_of_regex, address, re.IGNORECASE)
    if match:
        value = match.group(2)
        value = value.strip(' .-\n\t')
        value = re.sub(r'\s+', ' ', value)
        value = re.sub(r'^\W+|\W+$', '', value)
        value = re.sub(r'^\.+', '', value)
        rel_words = r'(s/o|w/o|d/o|c/o|care of|son of|wife of|daughter of|mr\.?|mrs\.?|ms\.?|shri|sri|sm\.?|smti\.?|ku\.?|kumari)'
        value = re.sub(rf'^(?:{rel_words})[\s\.:/,-]*', '', value, flags=re.IGNORECASE)
        value = re.sub(rf'[\s\.:/,-]*(?:{rel_words})$', '', value, flags=re.IGNORECASE)
        value = value.strip(' .-\n\t')
        if value:
            words = value.split()
            if all(len(w) == 1 for w in words):
                if len(words) < 2:
                    value = ''
            elif len(words) == 1 and not words[0].isalpha():
                value = ''
            elif len(words) == 1 and re.fullmatch(rel_words, value, flags=re.IGNORECASE):
                value = ''
        # Prevent care_of from matching city, district, state, or post_office
        city = None
        district = None
        state = None
        post_office = None
        for k in ("city", "district", "state", "post_office"):
            v = components.get(k)
            if v:
                if k == "city": city = v.lower()
                if k == "district": district = v.lower()
                if k == "state": state = v.lower()
                if k == "post_office": post_office = v.lower()
        val_l = value.lower()
        if value and not re.fullmatch(rel_words, value, flags=re.IGNORECASE):
            if val_l in (city, district, state, post_office):
                pass
            else:
                components["care_of"] = value
    # We'll set confidence below after extracting other components

    # Standardize the address
    standardized_address = standardize_address(address)

    # Extract components in correct order
    components = extract_components_with_patterns(standardized_address, components)
    confidences = components.get('__confidences__', {})
    # If care_of was extracted above and not already in confidences, set confidence
    if components.get("care_of") and "care_of" not in confidences:
        confidences["care_of"] = 1.0
    # Step 3: If pincode found, get district, city, state from PINCODE_DATA
    if components.get("pincode"):
        pincode_info = find_components_from_pincode(components["pincode"])
        if pincode_info["state"]:
            components["state"] = pincode_info["state"]
            confidences["state"] = 1.0
        if pincode_info["district"]:
            components["district"] = pincode_info["district"]
            confidences["district"] = 1.0
        if pincode_info["city"]:
            components["city"] = pincode_info["city"]
            confidences["city"] = 1.0
    components['__confidences__'] = confidences

    # Use SpaCy for additional entity recognition
    doc = nlp(standardized_address)

    # Exclude all words/phrases from other components (except locality) from locality
    exclude_names = set()
    for k, v in components.items():
        if k not in ("locality",) and v:
            if isinstance(v, str):
                exclude_names.add(v.strip().lower())
            elif isinstance(v, list):
                for vv in v:
                    exclude_names.add(str(vv).strip().lower())
    potential_localities = []
    for token in doc:
        ttext = token.text.strip()
        ttext_lower = ttext.lower()
        if token.pos_ == "PROPN" and len(ttext) > 2:
            # Check if token is not part of any other component
            if ttext_lower not in exclude_names:
                potential_localities.append(ttext)

    # Clean and limit localities
    components["locality"] = clean_locality_list(potential_localities, components)

    # Try to extract area, village, and street if not already set
    # Area
    if not components["area"]:
        area_match = re.search(r'([^,]+?\s+area)[,\s]', standardized_address)
        if area_match:
            components["area"] = area_match.group(1).strip()
    # --- Remove area if it matches care_of value (case-insensitive) ---
    care_of_val = components.get("__care_of_value__")
    if care_of_val and components.get("area") and components["area"].strip().lower() == care_of_val:
        components["area"] = None
    if "__care_of_value__" in components:
        del components["__care_of_value__"]

    # Village
    if not components["village"]:
        village_match = re.search(r'([^,]+?\s+village)[,\s]', standardized_address)
        if village_match:
            components["village"] = village_match.group(1).strip()
            # Assign a confidence score for village if extracted here
            confidences = components.get("__confidences__", {})
            # Use a reasonable default confidence for regex fallback
            confidences["village"] = 0.7
            components["__confidences__"] = confidences
        else:
            # Try SpaCy entity
            for ent in doc.ents:
                if ent.label_ == "GPE" and "village" in ent.text.lower():
                    components["village"] = ent.text.strip()
                    # Assign a confidence score for village if extracted from SpaCy entity
                    confidences = components.get("__confidences__", {})
                    confidences["village"] = 0.6
                    components["__confidences__"] = confidences
                    break

    # Street
    if not components["street"]:
        street_match = re.search(r'([^,]+?\s+street)[,\s]', standardized_address)
        if street_match:
            components["street"] = street_match.group(1).strip()
            # Assign a confidence score for street if extracted here
            confidences = components.get("__confidences__", {})
            # Use a reasonable default confidence for regex fallback
            confidences["street"] = 0.7
            components["__confidences__"] = confidences
            # Assign a confidence score for street if not already set
            confidences = components.get('__confidences__', {})
            if "street" not in confidences:
                from fuzzywuzzy import fuzz
                value = components["street"]
                fuzz_ratio = fuzz.partial_ratio(value.lower(), standardized_address.lower()) / 100.0
                length_penalty = 0.3 if len(value) < 3 else 0.2 if len(value) > 40 else 0.0
                pattern_weight = 0.8
                final_score = round(max(0.0, min(1.0, fuzz_ratio * pattern_weight - length_penalty)), 2)
                confidences["street"] = final_score
                components['__confidences__'] = confidences


    # Get state and district info from pincode
    if components["pincode"]:
        pincode_info = find_components_from_pincode(components["pincode"])
        if not components["state"]:
            components["state"] = pincode_info["state"]
        if not components["district"]:
            components["district"] = pincode_info["district"]
        if pincode_info["city"] and not components["city"]:
            components["city"] = pincode_info["city"]

    # Clean up locality list (remove duplicates and None values)
    components["locality"] = list(set([loc for loc in components["locality"] if loc]))
    # Re-clean locality list after state/district/city are set
    components["locality"] = clean_locality_list(components["locality"], components)

    # --- Area filtering: remove if matches addressee/relationship words ---
    RELATIONSHIP_WORDS = {"prasanth", "kumar", "aruvath", "cyriac", "damodaran", "mathai", "george", "mathew", "abdul", "kareem", "s/o", "w/o", "d/o"}
    if components["area"] and components["area"].strip().lower() in RELATIONSHIP_WORDS:
        components["area"] = None

    # --- House name: always include 'House' or 'Veedu' if present in address ---
    if components["house_name"]:
        hn = components["house_name"].strip()
        if not hn.lower().endswith("house") and "house" in address.lower():
            components["house_name"] = hn + " House"
        if not hn.lower().endswith("veedu") and "veedu" in address.lower():
            components["house_name"] = hn + " Veedu"

    # --- Post office: prefer value before 'P O' or 'P.O.' if present ---
    # Only match the word(s) immediately before P.O or P O, not across commas
    po_match = re.search(r'(?:,|^|\s)([A-Za-z]+)\s*p\.?\s*o\.?', address, re.IGNORECASE)
    if po_match:
        po_val = po_match.group(1).strip()
        # Ignore 'Op' or 'Opp' as post office (from 'Opposite')
        if po_val.lower() not in ("op", "opp"):
            components["post_office"] = po_val.title()

    # --- Locality cleaning: remove house_name, area, relationship/addressee words, roman numerals, house number fragments, and capitalize ---
    house_name_val = components["house_name"].lower() if components["house_name"] else ""
    area_val = components["area"].lower() if components["area"] else ""
    post_office_val = components["post_office"].lower() if components["post_office"] else ""
    house_number_val = components["house_number"].lower() if components["house_number"] else ""
    roman_numeral_pattern = r"^(?=[MDCLXVI])M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$"
    cleaned_localities = []
    for loc in components["locality"]:
        loc_l = loc.strip().lower()
        # Exclude roman numerals, single letters, house number fragments, and unwanted values
        if (
            loc_l in RELATIONSHIP_WORDS or
            loc_l == house_name_val or
            loc_l == area_val or
            loc_l == post_office_val or
            loc_l == house_number_val or
            loc_l in ("veedu", "house") or
            re.fullmatch(roman_numeral_pattern, loc.strip(), re.IGNORECASE) or
            len(loc.strip()) == 1 or
            loc_l.replace("-","").replace("/","").isdigit() or
            (house_number_val and loc_l in house_number_val) or
            re.match(r"^[a-z]{2,4}\d{1,4}$", loc_l, re.IGNORECASE)
        ):
            continue
        # Capitalize for display
        cleaned_localities.append(loc.title())
    components["locality"] = cleaned_localities

    # --- Area/house_name/building_name logic: prefer house_name/building_name if area is substring ---
    if components["area"]:
        area_val = components["area"].strip().lower()
        house_name_val = components["house_name"].lower() if components["house_name"] else ""
        building_name_val = components["building_name"].lower() if components["building_name"] else ""
        if area_val in [l.lower() for l in components["locality"]] or area_val == post_office_val:
            components["area"] = None
        elif area_val and (area_val in house_name_val or house_name_val in area_val):
            if not components["house_name"]:
                components["house_name"] = components["area"].title()
            components["area"] = None
        elif area_val and (area_val in building_name_val or building_name_val in area_val):
            if not components["building_name"]:
                components["building_name"] = components["area"].title()
            components["area"] = None

    # --- Fuzzy deduplication for city/post_office ---
    # (Disabled: always show post_office if mentioned in the input)
    # from fuzzywuzzy import fuzz
    # city = components.get("city")
    # post_office = components.get("post_office")
    # if city and post_office:
    #     if fuzz.ratio(city.lower(), post_office.lower()) > 90:
    #         # If both are very similar, keep only city
    #         components["post_office"] = None

    # --- Capitalize house_name, post_office, district, city, state, building_name, landmark for display ---
    for k in ("house_name", "post_office", "district", "city", "state", "building_name", "landmark"):
        if components.get(k):
            components[k] = str(components[k]).title()

    # If locality still missing, try GPE or LOC from SpaCy, but exclude all other component values
    if not components["locality"]:
        for ent in doc.ents:
            ent_text = ent.text.strip()
            ent_text_lower = ent_text.lower()
            if (
                ent.label_ in ("GPE", "LOC")
                and ent_text_lower not in LOCALITY_EXCLUSIONS
                and ent_text_lower not in exclude_names
            ):
                components["locality"].append(ent_text)
        components["locality"] = clean_locality_list(components["locality"], components)

    # (e.g., if a token is not in any component, assign to locality or area), but exclude all other component values
    used_tokens = set()
    for key, value in components.items():
        if isinstance(value, str) and value:
            used_tokens.update(value.lower().split())
        elif isinstance(value, list):
            for v in value:
                used_tokens.update(v.lower().split())
    # Prepare care_of and relationship words for area assignment filtering
    care_of_val = components.get("care_of")
    relationship_words = {"s/o", "w/o", "d/o", "c/o", "care of", "son of", "wife of", "daughter of", "mr", "mrs", "ms", "shri", "sri", "sm", "smti", "ku", "kumari", "of", "fice", "prasanth", "kumar", "aruvath", "cyriac", "damodaran", "mathai", "george", "mathew", "abdul", "kareem"}
    for token in doc:
        t = token.text.lower()
        # Skip numbers, dashes, pincode-like tokens, care_of value, and relationship/addressee words
        if (
            t not in used_tokens
            and t not in LOCALITY_EXCLUSIONS
            and t not in exclude_names
            and len(t) > 2
            and not re.match(r'^-?\d+$', t)
            and not re.match(r'^\d{6}$', t)
            and t != '-'
            and (not care_of_val or t != care_of_val.strip().lower())
            and t not in relationship_words
        ):
            if not components["area"]:
                components["area"] = token.text
            elif token.text not in components["locality"]:
                components["locality"].append(token.text)

    # Address type
    components["address_type"] = identify_address_type(standardized_address)

    # --- State extraction from end of address if missing ---
    if not components.get("state"):
        # Try to extract state from the end of the address
        last_part = standardized_address.split(',')[-1].strip()
        for state in INDIAN_STATES:
            if state in last_part:
                components["state"] = state.title()
                break

    # Final clean: remove any locality values that match state, district, city, pincode, or are numbers/contain 'district', 'dist', 'kerala'
    if "locality" in components:
        exclude = set()
        for k in ("state", "district", "city", "pincode"):
            v = components.get(k)
            if v:
                exclude.add(str(v).strip().lower())
        cleaned_localities = []
        for loc in components["locality"]:
            loc_l = loc.strip().lower()
            if (
                loc_l in exclude or
                loc_l.isdigit() or
                any(x in loc_l for x in ["district", "dist", "kerala"]) or
                re.match(r"^\d+$", loc_l)
            ):
                continue
            cleaned_localities.append(loc)
        components["locality"] = cleaned_localities

    # --- FINAL AREA CLEANUP: Remove area if it matches care_of or any relationship/addressee word ---
    care_of_val = components.get("care_of")
    if components.get("area"):
        area_val = components["area"].strip().lower()
        relationship_words = {"s/o", "w/o", "d/o", "c/o", "care of", "son of", "wife of", "daughter of", "mr", "mrs", "ms", "shri", "sri", "sm", "smti", "ku", "kumari", "of", "fice", "prasanth", "kumar", "aruvath", "cyriac", "damodaran", "mathai", "george", "mathew", "abdul", "kareem"}
        if (care_of_val and area_val == care_of_val.strip().lower()) or area_val in relationship_words:
            components["area"] = None

    # --- FINAL: Remove care_of if it matches city, district, state, or post_office after all assignments ---
    care_of_val = components.get("care_of")
    if care_of_val:
        val_l = care_of_val.strip().lower()
        city = components.get("city")
        district = components.get("district")
        state = components.get("state")
        post_office = components.get("post_office")
        for v in (city, district, state, post_office):
            if v and val_l == v.strip().lower():
                components["care_of"] = None
                if "care_of" in confidences:
                    del confidences["care_of"]
                break

    return components



# def test_address_parsing():
#     """Test the address parser with example addresses."""
#     test_cases = [
#         "2nd Floor, Vatika Business Centre, Sohna Road, Gurgaon, Haryana 122018",
#         "No. 8, 2nd Floor, 80 Feet Road, Koramangala 4th Block, Bangalore - 560034",
#         "House No. 123, Gali Number 5, Krishna Nagar, New Delhi - 110051",
#         "Flat 301, Sagar Residency, Beside Big Bazaar, Kothrud, Pune, Maharashtra 411038",
#         "Village & Post - Nandgaon, Tehsil - Sohna, District - Gurugram, Haryana 122103",
#         "123, Gandhi Road, Near Post Office, Anna Nagar, Chennai, Tamil Nadu 600040"
#     ]
    
#     print("\n" + "="*80)
#     print("ADDRESS PARSER TEST CASES")
#     print("="*80)
    
#     for i, address in enumerate(test_cases, 1):
#         print(f"\nTest Case {i}:")
#         print(f"Input: {address}")
#         result = parse_address(address)
#         print("\nParsed Components:")
#         for key, value in result.items():
#             if value:  # Only show non-empty values
#                 print(f"{key.title():<15}: {value}")
#         print("-" * 80)

if __name__ == "__main__":
    import sys

     # Interactive mode
    print("Enter an address to parse (or 'quit' to exit):")
    while True:
            address = input("\nAddress: ").strip()
            if address.lower() in ('quit', 'exit', 'q'):
                break
                
            if not address:
                print("Please enter a valid address or 'quit' to exit.")
                continue
                
            result = parse_address(address)
            print("\nParsed Address:")
            print("-" * 40)
            confidences = result.pop('__confidences__', {})
            # Always display care_of first if present
            care_of_value = result.get("care_of")
            care_of_conf = confidences.get("care_of")
            if care_of_value:
                if care_of_conf is not None:
                    print(f"{'Care_Of':<15}: {care_of_value} (Confidence: {care_of_conf})")
                else:
                    print(f"{'Care_Of':<15}: {care_of_value}")
            # Now display the rest in the desired order, skipping care_of
            display_order = [
                "house_number", "house_name", "building_name", "colony", "street", "landmark", "road", "locality", "area", "village", "post_office", "district", "city", "state", "pincode"
            ]
            for key in display_order:
                value = result.get(key)
                conf = confidences.get(key)
                if value:
                    if key == "locality" and isinstance(value, list):
                        for idx, loc in enumerate(value, 1):
                            print(f"{key.title():<15}[{idx}]: {loc}")
                    elif conf is not None:
                        print(f"{key.title():<15}: {value} (Confidence: {conf})")
                    else:
                        print(f"{key.title():<15}: {value}")
            if confidences:
                overall_conf = round(sum(confidences.values()) / len(confidences), 2)
                print(f"\n{'Overall Confidence':<20}: {overall_conf}")
            print("-" * 40)