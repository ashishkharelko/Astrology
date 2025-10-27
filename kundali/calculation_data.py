import swisseph as swe
import math
from datetime import datetime, timedelta
import re
import pytz
import logging
from astral import LocationInfo
from astral.sun import sun

# Set up logging
logger = logging.getLogger(__name__)

# Constants (unchanged, included for completeness)
ZODIAC_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]
PLANETS_LIST = [
    {"name": "Sun", "id": swe.SUN, "symbol": "☉"},
    {"name": "Moon", "id": swe.MOON, "symbol": "☽"},
    {"name": "Mercury", "id": swe.MERCURY, "symbol": "☿"},
    {"name": "Venus", "id": swe.VENUS, "symbol": "♀"},
    {"name": "Mars", "id": swe.MARS, "symbol": "♂"},
    {"name": "Jupiter", "id": swe.JUPITER, "symbol": "♃"},
    {"name": "Saturn", "id": swe.SATURN, "symbol": "♄"},
    {"name": "Rahu", "id": swe.MEAN_NODE, "symbol": "☊"},
    {"name": "Ketu", "id": swe.MEAN_NODE, "symbol": "☋"}
]
TITHI_NAMES = [
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami",
    "Ashtami", "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi",
    "Purnima", "Amavasya"
]
NAKSHATRA_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
    "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
    "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
    "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati"
]
YOGA_NAMES = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma",
    "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
    "Siddhi", "Vyatipata", "Variyana", "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha",
    "Shukla", "Brahma", "Indra", "Vaidhriti"
]
KARANA_NAMES = [
    "Bava", "Balava", "Kaulava", "Taitila", "Garija", "Vanija", "Vishti", "Shakuni",
    "Chatushpada", "Naga", "Kimstughna"
]
VARA_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
NAKSHATRA_ATTRIBUTES = {
    "Ashwini": {"gana": "Deva", "varna": "Kshatriya", "yoni": "Horse", "tatva": "Fire"},
    "Bharani": {"gana": "Manushya", "varna": "Mleccha", "yoni": "Elephant", "tatva": "Earth"},
    "Krittika": {"gana": "Rakshasa", "varna": "Brahmin", "yoni": "Sheep", "tatva": "Fire"},
    "Rohini": {"gana": "Manushya", "varna": "Shudra", "yoni": "Serpent", "tatva": "Earth"},
    "Mrigashira": {"gana": "Deva", "varna": "Shudra", "yoni": "Serpent", "tatva": "Earth"},
    "Ardra": {"gana": "Manushya", "varna": "Shudra", "yoni": "Dog", "tatva": "Water"},
    "Punarvasu": {"gana": "Deva", "varna": "Vaishya", "yoni": "Cat", "tatva": "Water"},
    "Pushya": {"gana": "Deva", "varna": "Sun", "yoni": "Sheep", "tatva": "Water"},
    "Ashlesha": {"gana": "Rakshasa", "varna": "Sat", "yoni": "Cat", "tatva": "Water"},
    "Magha": {"gana": "Rakshasa", "varna": "Shudra", "yoni": "Rat", "tatva": "Water"},
    "Purva Phalguni": {"gana": "Manushya", "varna": "Brahmin", "yoni": "Rat", "tatva": "Water"},
    "Uttara Phalguni": {"gana": "Manushya", "varna": "Saturn", "yoni": "Cow", "tatva": "Fire"},
    "Hasta": {"gana": "Deva", "varna": "Vaishya", "yoni": "Buffalo", "tatva": "Fire"},
    "Chitra": {"gana": "Rakshasa", "varna": "Shudra", "yoni": "Tiger", "tatva": "Fire"},
    "Swati": {"gana": "Deva", "varna": "Shudra", "yoni": "Buffalo", "tatva": "Fire"},
    "Vishakha": {"gana": "Rakshasa", "varna": "Mleccha", "yoni": "Tiger", "tatva": "Fire"},
    "Anuradha": {"gana": "Deva", "varna": "Shudra", "yoni": "Deer", "tatva": "Fire"},
    "Jyeshtha": {"gana": "Rakshasa", "varna": "Shudra", "yoni": "Deer", "tatva": "Water"},
    "Mula": {"gana": "Rakshasa", "varna": "Shudra", "yoni": "Dog", "tatva": "Fire"},
    "Purva Ashadha": {"gana": "Manushya", "varna": "Brahmin", "yoni": "Monkey", "tatva": "Water"},
    "Uttara Ashadha": {"gana": "Manushya", "varna": "Kshatriya", "yoni": "Mongoose", "tatva": "Earth"},
    "Shravana": {"gana": "Deva", "varna": "Mleccha", "yoni": "Monkey", "tatva": "Air"},
    "Dhanishta": {"gana": "Rakshasa", "varna": "Shudra", "yoni": "Lion", "tatva": "Air"},
    "Shatabhisha": {"gana": "Rakshasa", "varna": "Shudra", "yoni": "Horse", "tatva": "Air"},
    "Purva Bhadrapada": {"gana": "Manushya", "varna": "Brahmin", "yoni": "Lion", "tatva": "Water"},
    "Uttara Bhadrapada": {"gana": "Manushya", "varna": "Kshatriya", "yoni": "Cow", "tatva": "Water"},
    "Revati": {"gana": "Deva", "varna": "Shudra", "yoni": "Elephant", "tatva": "Water"}
}
DASHA_PERIODS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17
}
NAKSHATRA_DASHA_LORDS = [
    ("Ashwini", "Ketu"), ("Bharani", "Venus"), ("Krittika", "Sun"),
    ("Rohini", "Moon"), ("Mrigashira", "Mars"), ("Ardra", "Rahu"),
    ("Punarvasu", "Jupiter"), ("Pushya", "Saturn"), ("Ashlesha", "Mercury"),
    ("Magha", "Ketu"), ("Purva Phalguni", "Venus"), ("Uttara Phalguni", "Sun"),
    ("Hasta", "Moon"), ("Chitra", "Mars"), ("Swati", "Rahu"),
    ("Vishakha", "Jupiter"), ("Anuradha", "Saturn"), ("Jyeshtha", "Mercury"),
    ("Mula", "Ketu"), ("Purva Ashadha", "Venus"), ("Uttara Ashadha", "Sun"),
    ("Shravana", "Moon"), ("Dhanishta", "Mars"), ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Jupiter"), ("Uttara Bhadrapada", "Saturn"), ("Revati", "Mercury")
]
PLANET_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
NAKSHATRA_LORDS = NAKSHATRA_DASHA_LORDS
SUB_LORD_DURATIONS = {
    "Ketu": 0.777777, "Venus": 2.222222, "Sun": 0.666666, "Moon": 1.111111,
    "Mars": 0.777777, "Rahu": 2.0, "Jupiter": 1.777777, "Saturn": 2.111111, "Mercury": 1.888888
}
RASHI_LORDS = {
    0: "Mars", 1: "Venus", 2: "Mercury", 3: "Moon", 4: "Sun",
    5: "Mercury", 6: "Venus", 7: "Mars", 8: "Jupiter", 9: "Saturn",
    10: "Saturn", 11: "Jupiter"
}
HORA_ORDER = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
CHOUGHADIYA_ORDER = ["Amrit", "Shubh", "Labh", "Char", "Rog", "Kaal", "Udveg"]
MUHURAT_TYPES = ["Abhijit", "Brahma", "Shubh"]
GANA_NAMES = ['Deva', 'Manushya', 'Rakshasa']
VARNA_NAMES = ['Brahmin', 'Kshatriya', 'Vaishya', 'Shudra']
YONI_NAMES = ['Horse', 'Elephant', 'Sheep', 'Serpent', 'Dog', 'Cat', 'Rat', 'Cow', 'Buffalo', 'Tiger', 'Hare', 'Monkey', 'Lion', 'Mongoose']
TATVA_NAMES = ['Earth', 'Water', 'Fire', 'Air', 'Ether']
SUB_LORD_TABLE = {
    nakshatra: [
        (0.0, 0.777777, "Ketu"),
        (0.777777, 3.0, "Venus"),
        (3.0, 3.666666, "Sun"),
        (3.666666, 4.777777, "Moon"),
        (4.777777, 5.555554, "Mars"),
        (5.555554, 7.555554, "Rahu"),
        (7.555554, 9.333331, "Jupiter"),
        (9.333331, 11.444442, "Saturn"),
        (11.444442, 13.333333, "Mercury")
    ] for nakshatra in NAKSHATRA_NAMES
}
SUB_SUB_LORD_TABLE = {
    planet: [
        (0.0, 0.036296, "Ketu"),
        (0.036296, 0.103704, "Venus"),
        (0.103704, 0.134815, "Sun"),
        (0.134815, 0.186296, "Moon"),
        (0.186296, 0.222592, "Mars"),
        (0.222592, 0.316296, "Rahu"),
        (0.316296, 0.399259, "Jupiter"),
        (0.399259, 0.497777, "Saturn"),
        (0.497777, 0.585926, "Mercury")
    ] for planet in PLANET_ORDER
}

def get_sub_lord(nakshatra, nakshatra_deg):
    """Get sub-lord for a given nakshatra and degree."""
    for start, end, lord in SUB_LORD_TABLE[nakshatra]:
        if start <= nakshatra_deg < end:
            return lord
    logger.warning(f"No sub-lord found for nakshatra {nakshatra} at {nakshatra_deg} degrees")
    return "Ketu"  # Fallback

def get_sub_sub_lord(sub_lord, sub_sub_deg):
    """Get sub-sub-lord for a given sub-lord and degree."""
    sub_lord_span = SUB_LORD_DURATIONS[sub_lord]
    for start, end, lord in SUB_SUB_LORD_TABLE[sub_lord]:
        if start * sub_lord_span <= sub_sub_deg < end * sub_lord_span:
            return lord
    logger.warning(f"No sub-sub-lord found for sub-lord {sub_lord} at {sub_sub_deg} degrees")
    return "Ketu"  # Fallback

def calculate_hora(sunrise, sunset, dt, lat, lon):
    """Calculate day and night Hora for a given date and place."""
    day_length = (sunset - sunrise).total_seconds() / 3600  # Hours
    night_length = (24 - day_length)  # Hours
    hora_duration = 1  # 1 hour per Hora
    day_horas = []
    night_horas = []
    
    try:
        current_time = sunrise
        day_hora_index = VARA_NAMES.index(dt.strftime("%A"))
        for i in range(int(day_length)):
            hora_planet = HORA_ORDER[(day_hora_index + i) % 7]
            day_horas.append({
                'planet': hora_planet,
                'start': current_time.strftime("%H:%M:%S"),
                'end': (current_time + timedelta(hours=1)).strftime("%H:%M:%S"),
                'auspicious': hora_planet in ["Jupiter", "Venus", "Mercury"]
            })
            current_time += timedelta(hours=1)
        
        current_time = sunset
        for i in range(int(night_length)):
            hora_planet = HORA_ORDER[(day_hora_index + int(day_length) + i) % 7]
            night_horas.append({
                'planet': hora_planet,
                'start': current_time.strftime("%H:%M:%S"),
                'end': (current_time + timedelta(hours=1)).strftime("%H:%M:%S"),
                'auspicious': hora_planet in ["Jupiter", "Venus", "Mercury"]
            })
            current_time += timedelta(hours=1)
        
        logger.debug(f"Hora calculated: {len(day_horas)} day horas, {len(night_horas)} night horas")
        return {'day_horas': day_horas, 'night_horas': night_horas}
    except Exception as e:
        logger.error(f"Error in calculate_hora: {str(e)}", exc_info=True)
        return {'day_horas': [], 'night_horas': []}

def calculate_chaughadiya(sunrise, sunset, dt, lat, lon):
    """Calculate day and night Chaughadiya for a given date and place."""
    day_length = (sunset - sunrise).total_seconds() / 3600
    night_length = (24 - day_length)
    chaughadiya_duration = day_length / 8
    day_chaughadiya = []
    night_chaughadiya = []
    
    try:
        current_time = sunrise
        day_chaughadiya_index = VARA_NAMES.index(dt.strftime("%A"))
        for i in range(8):
            chaughadiya_type = CHOUGHADIYA_ORDER[(day_chaughadiya_index + i) % 7]
            day_chaughadiya.append({
                'type': chaughadiya_type,
                'start': current_time.strftime("%H:%M:%S"),
                'end': (current_time + timedelta(hours=chaughadiya_duration)).strftime("%H:%M:%S"),
                'auspicious': chaughadiya_type in ["Amrit", "Shubh", "Labh"]
            })
            current_time += timedelta(hours=chaughadiya_duration)
        
        current_time = sunset
        for i in range(8):
            chaughadiya_type = CHOUGHADIYA_ORDER[(day_chaughadiya_index + i + 1) % 7]
            night_chaughadiya.append({
                'type': chaughadiya_type,
                'start': current_time.strftime("%H:%M:%S"),
                'end': (current_time + timedelta(hours=chaughadiya_duration)).strftime("%H:%M:%S"),
                'auspicious': chaughadiya_type in ["Amrit", "Shubh", "Labh"]
            })
            current_time += timedelta(hours=chaughadiya_duration)
        
        logger.debug(f"Chaughadiya calculated: {len(day_chaughadiya)} day periods, {len(night_chaughadiya)} night periods")
        return {'day_chaughadiya': day_chaughadiya, 'night_chaughadiya': night_chaughadiya}
    except Exception as e:
        logger.error(f"Error in calculate_chaughadiya: {str(e)}", exc_info=True)
        return {'day_chaughadiya': [], 'night_chaughadiya': []}

def calculate_muhurat(sunrise, sunset, dt, lat, lon):
    """Calculate Muhurat for a given date and place."""
    day_length = (sunset - sunrise).total_seconds() / 3600
    muhurat_duration = day_length / 15
    muhurats = []
    
    try:
        abhijit_start = sunrise + timedelta(hours=day_length / 2 - 0.4)
        abhijit_end = sunrise + timedelta(hours=day_length / 2 + 0.4)
        muhurats.append({
            'type': "Abhijit",
            'start': abhijit_start.strftime("%H:%M:%S"),
            'end': abhijit_end.strftime("%H:%M:%S"),
            'auspicious': True
        })
        
        brahma_start = sunrise + timedelta(hours=0.5)
        muhurats.append({
            'type': "Brahma",
            'start': brahma_start.strftime("%H:%M:%S"),
            'end': (brahma_start + timedelta(hours=muhurat_duration)).strftime("%H:%M:%S"),
            'auspicious': True
        })
        
        shubh_start = sunrise + timedelta(hours=day_length - 1.5)
        muhurats.append({
            'type': "Shubh",
            'start': shubh_start.strftime("%H:%M:%S"),
            'end': (shubh_start + timedelta(hours=muhurat_duration)).strftime("%H:%M:%S"),
            'auspicious': True
        })
        
        logger.debug(f"Muhurat calculated: {len(muhurats)} periods")
        return muhurats
    except Exception as e:
        logger.error(f"Error in calculate_muhurat: {str(e)}", exc_info=True)
        return []

def calculate_houses_and_ascendant(jd, lat, lon):
    """Calculate houses and ascendant for KP chart."""
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    ayanamsa = swe.get_ayanamsa_ut(jd)
    ayanamsa_deg = int(ayanamsa)
    ayanamsa_min = int((ayanamsa - ayanamsa_deg) * 60)
    ayanamsa_sec = int(((ayanamsa - ayanamsa_deg) * 60 - ayanamsa_min) * 60)

    try:
        houses, ascmc = swe.houses_ex(jd, lat, lon, b'P', flags=swe.FLG_SIDEREAL)   # 'P' for Placidus houses
        logger.debug(f"Raw houses: {houses}")
        # Validate houses
        if any(math.isnan(cusp) for cusp in houses):
            logger.error("Invalid house cusps: contains NaN")
            raise ValueError("Invalid house cusps: contains NaN")
        if len(houses) != 12:
            logger.error(f"Invalid house cusps: expected 12, got {len(houses)}")
            raise ValueError(f"Invalid house cusps: expected 12, got {len(houses)}")
        # Normalize and sort houses to ensure they are in ascending order
        houses = [cusp % 360 for cusp in houses]
        if not all(houses[i] <= houses[(i + 1) % 12] or houses[(i + 1) % 12] < houses[i] for i in range(12)):
            logger.warning("House cusps not in expected order, sorting")
            houses = sorted(houses)
        logger.debug(f"Normalized houses: {houses}")

        ascendant_deg = ascmc[0]
        if math.isnan(ascendant_deg):
            logger.error("Invalid ascendant degree")
            raise ValueError("Invalid ascendant degree")
        ascendant_deg = ascendant_deg % 360
        ascendant_index = int(ascendant_deg // 30) % 12
        ascendant_rashi = ZODIAC_SIGNS[ascendant_index]

        house_data = {i: {'rashi': None, 'planets': []} for i in range(1, 13)}
        for house in range(1, 13):
            house_cusp = houses[house - 1]
            rashi_index = int(house_cusp // 30) % 12
            house_data[house]['rashi'] = f"{ZODIAC_SIGNS[rashi_index]}({rashi_index + 1})"
            logger.debug(f"KP House {house}: Cusp={house_cusp:.2f}, Rashi={ZODIAC_SIGNS[rashi_index]}")

        return houses, ascendant_rashi, ayanamsa_deg, ayanamsa_min, ayanamsa_sec, house_data
    except Exception as e:
        logger.error(f"Error in calculate_houses_and_ascendant: {str(e)}", exc_info=True)
        raise

def calculate_planet_positions(jd, houses):
    """Calculate planet positions with rashi lord, nakshatra lord, sub-lord, and sub-sub-lord."""
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    planet_positions = []
    nakshatra_span = 360 / 27
    for planet in PLANETS_LIST:
        planet_id = planet['id']
        planet_name = planet['name']
        planet_symbol = planet['symbol']
        try:
            pos_tuple, speed = swe.calc_ut(jd, planet_id, flags=swe.FLG_SIDEREAL)[:2]
            pos = pos_tuple[0]
            if math.isnan(pos):
                logger.error(f"Invalid position for planet {planet_name}: NaN")
                raise ValueError(f"Invalid position for planet {planet_name}")
            pos = pos % 360  # Normalize to 0-360
            logger.debug(f"Planet {planet_name}: Raw pos={pos_tuple[0]:.2f}, Normalized pos={pos:.2f}")
            sign_degree = pos % 30
            degree = int(sign_degree)
            minutes = int((sign_degree - degree) * 60)
            seconds = int(((sign_degree - degree) * 60 - minutes) * 60)
            retrograde = speed < 0 if planet_name not in ["Rahu", "Ketu"] else False
            if planet_name == "Ketu":
                pos = (pos + 180) % 360
                logger.debug(f"Ketu adjusted pos={pos:.2f}")

            # Determine house number
            house_num = None
            for i in range(12):
                cusp = houses[i]
                next_cusp = houses[(i + 1) % 12]
                if next_cusp < cusp:  # Handle 360° boundary
                    if pos >= cusp or pos < next_cusp:
                        house_num = i + 1
                        break
                else:
                    if cusp <= pos < next_cusp:
                        house_num = i + 1
                        break
            if house_num is None:
                logger.warning(f"Could not assign house for {planet_name} at pos={pos:.2f}, houses={houses}")
                house_num = 1  # Fallback to house 1
            logger.debug(f"Planet {planet_name}: House={house_num}")

            nakshatra_num = int(math.floor(pos / nakshatra_span))
            nakshatra = NAKSHATRA_NAMES[nakshatra_num]
            nakshatra_lord = next(lord for n, lord in NAKSHATRA_LORDS if n == nakshatra)
            nakshatra_deg = pos % nakshatra_span
            rashi_index = int(pos // 30) % 12
            rashi = ZODIAC_SIGNS[rashi_index]
            rashi_lord = RASHI_LORDS[rashi_index]

            sub_lord = get_sub_lord(nakshatra, nakshatra_deg)
            sub_lord_index = next(i for i, (_, _, lord) in enumerate(SUB_LORD_TABLE[nakshatra]) if lord == sub_lord)
            sub_lord_start = SUB_LORD_TABLE[nakshatra][sub_lord_index][0]
            sub_sub_deg = nakshatra_deg - sub_lord_start
            sub_sub_lord = get_sub_sub_lord(sub_lord, sub_sub_deg)

            planet_positions.append({
                'name': planet_name,
                'pos': pos,
                'degree': degree,
                'minutes': minutes,
                'seconds': seconds,
                'nakshatra': nakshatra,
                'nakshatra_lord': nakshatra_lord,
                'sub_lord': sub_lord,
                'sub_sub_lord': sub_sub_lord,
                'house': house_num,
                'retrograde': retrograde,
                'symbol': planet_symbol,
                'rashi': rashi,
                'rashi_lord': rashi_lord
            })
            logger.debug(f"Planet {planet_name}: Pos={pos:.2f}, Rashi={rashi}, Rashi Lord={rashi_lord}, House={house_num}, Nakshatra={nakshatra}, Sub-Lord={sub_lord}, Sub-Sub-Lord={sub_sub_lord}")
        except Exception as e:
            logger.error(f"Error processing planet {planet_name}: {str(e)}", exc_info=True)
            continue  # Skip invalid planets
    return planet_positions

def calculate_d1_house_data(ascendant_rashi):
    """Calculate house data for Vedic D-1 Chart (equal house division)."""
    ascendant_index = ZODIAC_SIGNS.index(ascendant_rashi)
    d1_house_data = {i: {'rashi': None, 'planets': []} for i in range(1, 13)}
    for house in range(1, 13):
        rashi_index = (ascendant_index + house - 1) % 12
        d1_house_data[house]['rashi'] = f"{ZODIAC_SIGNS[rashi_index]}({rashi_index + 1})"
        logger.debug(f"D-1 House {house}: Rashi={ZODIAC_SIGNS[rashi_index]}")
    return d1_house_data

def calculate_kp_cusps(houses):
    """Calculate KP house cusps with sub-lord and sub-sub-lord."""
    kp_cusps = []
    nakshatra_span = 360 / 27
    for i in range(12):
        cusp_pos = houses[i] % 360
        nakshatra_num = int(math.floor(cusp_pos / nakshatra_span))
        nakshatra = NAKSHATRA_NAMES[nakshatra_num]
        nakshatra_lord = next(lord for n, lord in NAKSHATRA_LORDS if n == nakshatra)
        nakshatra_deg = cusp_pos % nakshatra_span
        sub_lord = get_sub_lord(nakshatra, nakshatra_deg)
        sub_lord_index = next(i for i, (_, _, lord) in enumerate(SUB_LORD_TABLE[nakshatra]) if lord == sub_lord)
        sub_lord_start = SUB_LORD_TABLE[nakshatra][sub_lord_index][0]
        sub_sub_deg = nakshatra_deg - sub_lord_start
        sub_sub_lord = get_sub_sub_lord(sub_lord, sub_sub_deg)
        degree = int(cusp_pos % 30)
        minutes = int((cusp_pos % 30 - degree) * 60)
        seconds = int(((cusp_pos % 30 - degree) * 60 - minutes) * 60)
        kp_cusps.append({
            'house': i + 1,
            'pos': cusp_pos,
            'degree': degree,
            'minutes': minutes,
            'seconds': seconds,
            'rashi': ZODIAC_SIGNS[int(cusp_pos // 30) % 12],
            'nakshatra': nakshatra,
            'nakshatra_lord': nakshatra_lord,
            'sub_lord': sub_lord,
            'sub_sub_lord': sub_sub_lord
        })
        logger.debug(f"Cusp {i+1}: Pos={cusp_pos:.2f}, Rashi={ZODIAC_SIGNS[int(cusp_pos // 30) % 12]}, Nakshatra={nakshatra}, Sub-Lord={sub_lord}, Sub-Sub-Lord={sub_sub_lord}")
    return kp_cusps

def calculate_significators(houses, planet_positions):
    """Calculate house significators."""
    significators_list = []
    for house in range(1, 13):
        significator = {'house': house, 'A': [], 'B': [], 'C': [], 'D': []}
        significator['A'] = [p['name'] for p in planet_positions if p['house'] == house]
        occupants = significator['A']
        for occupant in occupants:
            occupant_nakshatra = next(p['nakshatra'] for p in planet_positions if p['name'] == occupant)
            significator['B'].extend([p['name'] for p in planet_positions if p['nakshatra'] == occupant_nakshatra and p['name'] not in significator['B']])
        house_rashi = int(houses[house - 1] // 30) % 12
        house_lord = RASHI_LORDS[house_rashi]
        lord_houses = [i + 1 for i, cusp in enumerate(houses) if int(cusp // 30) % 12 in [k for k, v in RASHI_LORDS.items() if v == house_lord]]
        for lh in lord_houses:
            significator['C'].extend([p['name'] for p in planet_positions if p['house'] == lh and p['name'] not in significator['C']])
        lord_nakshatra = next(p['nakshatra'] for p in planet_positions if p['name'] == house_lord)
        significator['D'] = [p['name'] for p in planet_positions if p['nakshatra'] == lord_nakshatra and p['name'] not in significator['D']]
        significators_list.append(significator)
    return significators_list

def calculate_panchang(jd, lat, lon, dt):
    """Calculate Panchang details for a given Julian day, latitude, longitude, and datetime."""
    logger.debug(f"calculate_panchang called with jd={jd}, lat={lat}, lon={lon}, dt={dt}")
    panchang_data = {
        'tithi': 'N/A',
        'paksha': 'N/A',
        'vara': 'N/A',
        'nakshatra': 'N/A',
        'pada': 'N/A',
        'yoga': 'N/A',
        'karana': 'N/A',
        'gana': 'N/A',
        'varna': 'N/A',
        'yoni': 'N/A',
        'tatva': 'N/A',
        'sunrise': 'N/A',
        'sunset': 'N/A',
        'muhurat': [],
        'hora': {'day_horas': [], 'night_horas': []},
        'chaughadiya': {'day_chaughadiya': [], 'night_chaughadiya': []}
    }

    try:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        logger.debug("Set Lahiri ayanamsa")

        sunrise, sunset = None, None
        try:
            location = LocationInfo("Custom", "India", "Asia/Kolkata", lat, lon)
            s = sun(location.observer, date=dt.date(), tzinfo=pytz.timezone('Asia/Kolkata'))
            sunrise = s['sunrise']
            sunset = s['sunset']
            panchang_data['sunrise'] = sunrise.strftime('%H:%M:%S')
            panchang_data['sunset'] = sunset.strftime('%H:%M:%S')
            logger.debug(f"Sunrise: {panchang_data['sunrise']}, Sunset: {panchang_data['sunset']}")
        except Exception as e:
            logger.error(f"Error calculating sunrise/sunset: {str(e)}", exc_info=True)
            sunrise = dt.replace(hour=6, minute=0, second=0)
            sunset = dt.replace(hour=18, minute=0, second=0)
            panchang_data['sunrise'] = '06:00:00'
            panchang_data['sunset'] = '18:00:00'

        try:
            moon_pos = swe.calc_ut(jd, swe.MOON, flags=swe.FLG_SIDEREAL)[0][0]
            sun_pos = swe.calc_ut(jd, swe.SUN, flags=swe.FLG_SIDEREAL)[0][0]
            logger.debug(f"Moon position: {moon_pos}, Sun position: {sun_pos}")
        except Exception as e:
            logger.error(f"Error calculating planet positions: {str(e)}", exc_info=True)
            return panchang_data

        try:
            tithi_angle = (moon_pos - sun_pos) % 360
            tithi_num = min(int(tithi_angle / 12), 15)
            panchang_data['tithi'] = TITHI_NAMES[tithi_num]
            panchang_data['paksha'] = 'Shukla' if tithi_num < 15 else 'Krishna'
            logger.debug(f"Tithi: {panchang_data['tithi']}, Paksha: {panchang_data['paksha']}")
        except Exception as e:
            logger.error(f"Error calculating tithi: {str(e)}", exc_info=True)

        try:
            panchang_data['vara'] = VARA_NAMES[dt.weekday()]
            logger.debug(f"Vara: {panchang_data['vara']}")
        except Exception as e:
            logger.error(f"Error calculating vara: {str(e)}", exc_info=True)

        try:
            nakshatra_num = int(moon_pos / (360 / 27))
            nakshatra_deg = moon_pos % (360 / 27)
            panchang_data['nakshatra'] = NAKSHATRA_NAMES[nakshatra_num]
            panchang_data['pada'] = int(nakshatra_deg / (360 / 27 / 4)) + 1
            logger.debug(f"Nakshatra: {panchang_data['nakshatra']}, Pada: {panchang_data['pada']}")
        except Exception as e:
            logger.error(f"Error calculating nakshatra/pada: {str(e)}", exc_info=True)

        try:
            yoga_angle = (moon_pos + sun_pos) % 360
            yoga_num = int(yoga_angle / (360 / 27))
            panchang_data['yoga'] = YOGA_NAMES[yoga_num]
            logger.debug(f"Yoga: {panchang_data['yoga']}")
        except Exception as e:
            logger.error(f"Error calculating yoga: {str(e)}", exc_info=True)

        try:
            karana_num = int(tithi_angle / 6) % 11
            panchang_data['karana'] = KARANA_NAMES[karana_num]
            logger.debug(f"Karana: {panchang_data['karana']}")
        except Exception as e:
            logger.error(f"Error calculating karana: {str(e)}", exc_info=True)

        try:
            nakshatra = panchang_data['nakshatra']
            if nakshatra in NAKSHATRA_ATTRIBUTES:
                attrs = NAKSHATRA_ATTRIBUTES[nakshatra]
                panchang_data['gana'] = attrs['gana']
                panchang_data['varna'] = attrs['varna']
                panchang_data['yoni'] = attrs['yoni']
                panchang_data['tatva'] = attrs['tatva']
                logger.debug(f"Gana: {panchang_data['gana']}, Varna: {panchang_data['varna']}, Yoni: {panchang_data['yoni']}, Tatva: {panchang_data['tatva']}")
            else:
                logger.warning(f"Nakshatra {nakshatra} not found in NAKSHATRA_ATTRIBUTES")
        except Exception as e:
            logger.error(f"Error calculating gana/varna/yoni/tatva: {str(e)}", exc_info=True)

        try:
            panchang_data['muhurat'] = calculate_muhurat(sunrise, sunset, dt, lat, lon)
            logger.debug(f"Muhurat: {panchang_data['muhurat']}")
        except Exception as e:
            logger.error(f"Error calculating muhurat: {str(e)}", exc_info=True)
            panchang_data['muhurat'] = []

        try:
            panchang_data['hora'] = calculate_hora(sunrise, sunset, dt, lat, lon)
            logger.debug(f"Hora: {panchang_data['hora']}")
        except Exception as e:
            logger.error(f"Error calculating hora: {str(e)}", exc_info=True)
            panchang_data['hora'] = {'day_horas': [], 'night_horas': []}

        try:
            panchang_data['chaughadiya'] = calculate_chaughadiya(sunrise, sunset, dt, lat, lon)
            logger.debug(f"Chaughadiya: {panchang_data['chaughadiya']}")
        except Exception as e:
            logger.error(f"Error calculating chaughadiya: {str(e)}", exc_info=True)
            panchang_data['chaughadiya'] = {'day_chaughadiya': [], 'night_chaughadiya': []}

    except Exception as e:
        logger.error(f"Unexpected error in calculate_panchang: {str(e)}", exc_info=True)
    
    logger.debug(f"Returning panchang_data: {panchang_data}")
    return panchang_data

def calculate_dasha(dt, nakshatra, nakshatra_deg):
    """Calculate Vimshottari Dasha."""
    birth_date = dt
    nakshatra_dasha = next((lord for n, lord in NAKSHATRA_DASHA_LORDS if n == nakshatra), "Ketu")
    nakshatra_duration = 120
    nakshatra_deg_per_year = (360 / 27) / nakshatra_duration
    nakshatra_progress = nakshatra_deg / (360 / 27)
    dasha_years = DASHA_PERIODS[nakshatra_dasha]
    elapsed_years = nakshatra_progress * dasha_years
    start_date = birth_date - timedelta(days=elapsed_years * 365.25)
    
    mahadasha_periods = []
    current_date = start_date
    maha_start_index = PLANET_ORDER.index(nakshatra_dasha)
    ordered_planets = PLANET_ORDER[maha_start_index:] + PLANET_ORDER[:maha_start_index]
    for planet in ordered_planets:
        period_years = DASHA_PERIODS[planet]
        end_date = current_date + timedelta(days=period_years * 365.25)
        mahadasha_periods.append({
            'planet': planet,
            'start_date': current_date.strftime("%d-%m-%Y"),
            'end_date': end_date.strftime("%d-%m-%Y"),
            'is_current': datetime.strptime(current_date.strftime("%Y-%m-%d"), "%Y-%m-%d") <= datetime.now() <= datetime.strptime(end_date.strftime("%Y-%m-%d"), "%Y-%m-%d")
        })
        current_date = end_date
    
    current_mahadasha = next((p for p in mahadasha_periods if p['is_current']), mahadasha_periods[0])
    maha_planet = current_mahadasha['planet']
    maha_start = datetime.strptime(current_mahadasha['start_date'], "%d-%m-%Y")
    maha_duration_years = DASHA_PERIODS[maha_planet]
    maha_duration_days = maha_duration_years * 365.25

    antardasha_periods = []
    anta_duration_days = maha_duration_days * DASHA_PERIODS[maha_planet] / nakshatra_duration
    anta_start = maha_start
    anta_start_index = PLANET_ORDER.index(maha_planet)
    anta_ordered_planets = PLANET_ORDER[anta_start_index:] + PLANET_ORDER[:anta_start_index]
    for planet in anta_ordered_planets:
        anta_end = anta_start + timedelta(days=anta_duration_days)
        antardasha_periods.append({
            'planet': planet,
            'start_date': anta_start.strftime("%d-%m-%Y"),
            'end_date': anta_end.strftime("%d-%m-%Y"),
            'is_current': datetime.strptime(anta_start.strftime("%Y-%m-%d"), "%Y-%m-%d") <= datetime.now() <= datetime.strptime(anta_end.strftime("%Y-%m-%d"), "%Y-%m-%d")
        })
        anta_start = anta_end
    
    current_antardasha = next((p for p in antardasha_periods if p['is_current']), antardasha_periods[0])
    anta_planet = current_antardasha['planet']
    anta_start = datetime.strptime(current_antardasha['start_date'], "%d-%m-%Y")
    anta_end = datetime.strptime(current_antardasha['end_date'], "%d-%m-%Y")
    anta_duration_days_actual = (anta_end - anta_start).days

    pratyantardasha_periods = []
    pratyanta_duration_days = anta_duration_days_actual * DASHA_PERIODS[anta_planet] / nakshatra_duration
    pratyanta_start = anta_start
    pratyanta_start_index = PLANET_ORDER.index(anta_planet)
    pratyanta_ordered_planets = PLANET_ORDER[pratyanta_start_index:] + PLANET_ORDER[:pratyanta_start_index]
    for planet in pratyanta_ordered_planets:
        pratyanta_end = pratyanta_start + timedelta(days=pratyanta_duration_days)
        pratyantardasha_periods.append({
            'planet': planet,
            'start_date': pratyanta_start.strftime("%d-%m-%Y"),
            'end_date': pratyanta_end.strftime("%d-%m-%Y"),
            'is_current': datetime.strptime(pratyanta_start.strftime("%Y-%m-%d"), "%Y-%m-%d") <= datetime.now() <= datetime.strptime(pratyanta_end.strftime("%Y-%m-%d"), "%Y-%m-%d")
        })
        pratyanta_start = pratyanta_end
        logger.debug(f"Pratyantardasha for {planet}: start={pratyanta_start.strftime('%Y-%m-%d')}, end={pratyanta_end.strftime('%Y-%m-%d')}")

    return {
        'mahadasha': mahadasha_periods,
        'antardasha': antardasha_periods,
        'pratyantardasha': pratyantardasha_periods
    }


def calculate_aspects(planet_positions, kp_cusps):
    logger.debug(f"planet_positions: {planet_positions}")
    logger.debug(f"kp_cusps: {kp_cusps}")
    aspect_data = {
        'planet_to_planet': [],
        'planet_to_cusp': []
    }
    aspect_angles = [
        {'angle': 30, 'orb': 3, 'style': 'bg-green-200'},
        {'angle': 60, 'orb': 5, 'style': 'bg-green-300'},
        {'angle': 120, 'orb': 8, 'style': 'bg-green-400'},
        {'angle': 45, 'orb': 3, 'style': 'bg-red-200'},
        {'angle': 90, 'orb': 5, 'style': 'bg-red-300'},
        {'angle': 180, 'orb': 8, 'style': 'bg-red-400'}
    ]

    # Planet-to-Planet Aspects (Forward Only)
    for i, planet1 in enumerate(planet_positions):
        aspects = {}
        for j, planet2 in enumerate(planet_positions[i+1:], start=i+1):
            angle = abs(planet1['pos'] - planet2['pos'])
            if angle > 180:
                angle = 360 - angle
            for aspect in aspect_angles:
                if abs(angle - aspect['angle']) <= aspect['orb']:
                    aspects[planet2['name']] = {
                        'angle': round(angle, 1),
                        'style': aspect['style']
                    }
                    break
        aspect_data['planet_to_planet'].append({
            'planet': planet1['name'],
            'symbol': planet1['symbol'],
            'aspects': aspects
        })
    logger.debug(f"planet_to_planet: {aspect_data['planet_to_planet']}")

    # Planet-to-Cusp Aspects
    for planet in planet_positions:
        aspects = {}
        for cusp in kp_cusps:
            angle = abs(planet['pos'] - cusp['pos'])
            if angle > 180:
                angle = 360 - angle
            for aspect in aspect_angles:
                if abs(angle - aspect['angle']) <= aspect['orb']:
                    # cusp_key = f"Cusp {cusp['house']}"
                    cusp_key = f"Cusp {cusp['house']}".strip()
                    aspects[cusp_key] = {
                        'angle': round(angle, 1),
                        'style': aspect['style']
                    }
                    break
        aspect_data['planet_to_cusp'].append({
            'planet': planet['name'],
            'symbol': planet['symbol'],
            'aspects': aspects
        })
    logger.debug(f"planet_to_cusp: {aspect_data['planet_to_cusp']}")

    return aspect_data   

def prepare_nakshatra_nadi_data(kp_data, house_data):
    planets_data = []
    
    # Define planet-to-rashi mapping (standardized to title case)
    planet_to_rashis = {
        'Sun': ['Leo'],
        'Moon': ['Cancer'],
        'Mars': ['Aries', 'Scorpio'],
        'Mercury': ['Gemini', 'Virgo'],
        'Jupiter': ['Sagittarius', 'Pisces'],
        'Venus': ['Taurus', 'Libra'],
        'Saturn': ['Capricorn', 'Aquarius'],
        'Rahu': [],  # Rahu/Ketu don't own rashis
        'Ketu': []
    }
    
    # Map each rashi to its corresponding house numbers (strip number suffix)
    rashi_to_houses = {}
    for house_num, house in house_data.items():
        rashi = house['rashi'].title()  # Ensure title case
        # Remove (number) suffix, e.g., 'Sagittarius(9)' -> 'Sagittarius'
        rashi = re.sub(r'\(\d+\)$', '', rashi).strip()
        if rashi not in rashi_to_houses:
            rashi_to_houses[rashi] = []
        rashi_to_houses[rashi].append(house_num)
    logger.debug(f"rashi_to_houses: {rashi_to_houses}")
    
    for planet in kp_data['planets']:
        planet_name = planet['name']
        logger.debug(f"Processing planet: {planet_name}")
        
        # 1. Find ALL houses where the planet is placed
        planet_houses = set()
        for h_num, h_data in house_data.items():
            for p in h_data['planets']:
                if p['name'] == planet_name:
                    planet_houses.add(h_num)
        logger.debug(f"{planet_name} houses: {planet_houses}")
        
        # 2. Determine if the planet is Tenanted or Untenanted
        tenanted_status = "Untenanted"
        for h_num in planet_houses:
            if len(house_data[h_num]['planets']) > 1:
                tenanted_status = "Tenanted"
                break
        logger.debug(f"{planet_name} tenanted status: {tenanted_status}")
        
        # 3. Find ALL houses where the planet's owned rashis are placed
        planet_rashi_houses = set()
        owned_rashis = planet_to_rashis.get(planet_name, [])
        logger.debug(f"{planet_name} owned rashis: {owned_rashis}")
        for rashi in owned_rashis:
            if rashi in rashi_to_houses:
                planet_rashi_houses.update(rashi_to_houses[rashi])
        logger.debug(f"{planet_name} rashi houses: {planet_rashi_houses}")
        
        # Combine planet's houses and its owned rashi houses as a comma-separated string
        pl_houses = ",".join(map(str, sorted(planet_houses.union(planet_rashi_houses)))) if planet_houses or planet_rashi_houses else "None"
        logger.debug(f"{planet_name} combined houses (pl_houses): {pl_houses}")
        
        # NL: Find Nakshatra Lord's houses + its owned rashi houses
        nl_planet = planet['nakshatra_lord']
        nl_houses = set()
        nl_rashi_houses = set()
        for h_num, h_data in house_data.items():
            for p in h_data['planets']:
                if p['name'] == nl_planet:
                    nl_houses.add(h_num)
                    nl_rashi = re.sub(r'\(\d+\)$', '', h_data['rashi'].title()).strip()
                    if nl_rashi in rashi_to_houses:
                        nl_rashi_houses.update(rashi_to_houses[nl_rashi])
        nl_owned_rashis = planet_to_rashis.get(nl_planet, [])
        for rashi in nl_owned_rashis:
            if rashi in rashi_to_houses:
                nl_rashi_houses.update(rashi_to_houses[rashi])
        nl_houses = ",".join(map(str, sorted(nl_houses.union(nl_rashi_houses)))) if nl_houses or nl_rashi_houses else "None"
        logger.debug(f"NL {nl_planet} combined houses: {nl_houses}")
        
        # SL: Find Sub Lord's houses + its owned rashi houses
        sl_planet = planet['sub_lord']
        sl_houses = set()
        sl_rashi_houses = set()
        for h_num, h_data in house_data.items():
            for p in h_data['planets']:
                if p['name'] == sl_planet:
                    sl_houses.add(h_num)
                    sl_rashi = re.sub(r'\(\d+\)$', '', h_data['rashi'].title()).strip()
                    if sl_rashi in rashi_to_houses:
                        sl_rashi_houses.update(rashi_to_houses[sl_rashi])
        sl_owned_rashis = planet_to_rashis.get(sl_planet, [])
        for rashi in sl_owned_rashis:
            if rashi in rashi_to_houses:
                sl_rashi_houses.update(rashi_to_houses[rashi])
        sl_houses = ",".join(map(str, sorted(sl_houses.union(sl_rashi_houses)))) if sl_houses or sl_rashi_houses else "None"
        logger.debug(f"SL {sl_planet} combined houses: {sl_houses}")
        
        planets_data.append({
            'name': planet_name,
            'symbol': planet['symbol'],
            'pl_houses': pl_houses,
            'nl_houses': nl_houses,
            'sl_houses': sl_houses,
            'nakshatra_lord': nl_planet,
            'sub_lord': sl_planet,
            'tenanted': tenanted_status
        })
    
    return planets_data