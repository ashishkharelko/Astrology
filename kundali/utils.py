import re
from datetime import datetime, timedelta
import pytz
import swisseph as swe
import logging
from astral import LocationInfo
from astral.sun import sun
from .models import Place

logger = logging.getLogger(__name__)

def validate_input(form_data, is_panchang=False):
    """Validate form input for date, time, and geoposition, and calculate sunrise/sunset."""
    yob_pattern = r'^(?P<yob_year>\d{4})-(?P<yob_month>\d{2})-(?P<yob_day>\d{2})$'
    dob_pattern = r'^(?P<dob_day>\d{2})-(?P<dob_month>\d{2})-(?P<dob_year>\d{4})$'
    tob_pattern = r'^(?P<tob_hour>\d{2}):(?P<tob_minute>\d{2})(?::(?P<tob_second>\d{2}))?$'

    if is_panchang:
        dt = datetime.now(pytz.timezone('Asia/Kolkata'))
        dob = dt.strftime("%Y-%m-%d")
        tob = dt.strftime("%H:%M:%S")
    else:
        dob = form_data['dob'].strip()
        tob = form_data['tob'].strip()
    
    logger.debug(f"Validating DOB: '{dob}', TOB: '{tob}'")

    # Sanitize dob
    dob = dob.replace('/', '-').replace('.', '-')  # Normalize separators
    logger.debug(f"Sanitized DOB: '{dob}'")

    # Validate dob
    yob_match = re.match(yob_pattern, dob)
    if yob_match:
        year = int(yob_match.group('yob_year'))
        month = int(yob_match.group('yob_month'))
        day = int(yob_match.group('yob_day'))
        logger.debug(f"Matched YYYY-MM-DD: {year}-{month}-{day}")
    else:
        dob_match = re.match(dob_pattern, dob)
        if dob_match:
            day = int(dob_match.group('dob_day'))
            month = int(dob_match.group('dob_month'))
            year = int(dob_match.group('dob_year'))
            dob = f"{year:04d}-{month:02d}-{day:02d}"
            logger.debug(f"Matched DD-MM-YYYY, reformatted to: {dob}")
        else:
            logger.error(f"Invalid DOB format: '{dob}'")
            raise ValueError("Invalid date of birth format. Expected YYYY-MM-DD or DD-MM-YYYY")

    if not (1 <= month <= 12 and 1 <= day <= 31 and (is_panchang or 1900 <= year <= 2100)):
        logger.error(f"Invalid date values: year={year}, month={month}, day={day}")
        raise ValueError("Invalid date values")

    # Validate tob
    tob_match = re.match(tob_pattern, tob)
    if not tob_match:
        logger.error(f"Invalid TOB format: '{tob}'")
        raise ValueError("Invalid time of birth format. Expected HH:MM or HH:MM:SS")
    hour = int(tob_match.group('tob_hour'))
    minute = int(tob_match.group('tob_minute'))
    second = int(tob_match.group('tob_second') or 0)
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        logger.error(f"Invalid time values: hour={hour}, minute={minute}, second={second}")
        raise ValueError("Invalid time values")
    logger.debug(f"Matched TOB: {hour}:{minute}:{second}")

    # Validate geoposition
    try:
        lat = float(form_data['latitude'])
        lon = float(form_data['longitude'])
    except (ValueError, KeyError) as e:
        logger.error(f"Invalid geoposition: {str(e)}")
        raise ValueError("Invalid latitude or longitude values")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        logger.error(f"Invalid geoposition: lat={lat}, lon={lon}")
        raise ValueError("Invalid latitude or longitude values")

    # Parse date and time
    try:
        dt = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M" if not tob_match.group('tob_second') else "%Y-%m-%d %H:%M:%S")
        logger.debug(f"Parsed datetime: {dt}")
    except ValueError as e:
        logger.error(f"Datetime parsing failed: {str(e)}")
        raise ValueError(f"Invalid datetime format: {str(e)}")

    dt = pytz.timezone('Asia/Kolkata').localize(dt)  # IST
    utc_dt = dt.astimezone(pytz.UTC)

    # Calculate sunrise and sunset
    try:
        location = LocationInfo("Custom", "India", "Asia/Kolkata", lat, lon)
        s = sun(location.observer, date=dt.date(), tzinfo=pytz.timezone('Asia/Kolkata'))
        sunrise = s['sunrise']
        sunset = s['sunset']
        logger.debug(f"Sunrise: {sunrise.strftime('%H:%M:%S')}, Sunset: {sunset.strftime('%H:%M:%S')}")
    except Exception as e:
        logger.error(f"Error calculating sunrise/sunset: {str(e)}")
        raise ValueError(f"Error calculating sunrise/sunset: {str(e)}")

    # Calculate Local Mean Time (LMT) adjustment
    standard_meridian = 82.5  # IST standard meridian (82°30'E)
    lon_diff = lon - standard_meridian
    lmt_adjustment = lon_diff * 4 / 60  # 4 minutes per degree
    lmt_dt = dt - timedelta(hours=lmt_adjustment)  # Subtract for LMT
    lmt_utc_dt = lmt_dt.astimezone(pytz.UTC)
    jd = swe.julday(lmt_utc_dt.year, lmt_utc_dt.month, lmt_utc_dt.day, 
                    lmt_utc_dt.hour + lmt_utc_dt.minute / 60.0 + lmt_utc_dt.second / 3600.0)
    jd = jd - 0.000015  # ~1.3 seconds earlier for cusp correction
    logger.debug(f"LMT adjustment: {lmt_adjustment:.6f} hours, LMT datetime: {lmt_dt}, Julian day: {jd}")

    # Get place
    place_id = form_data.get('place_id')
    if place_id:
        try:
            place = Place.objects.get(id=place_id)
            form_data['place'] = place.name
            logger.debug(f"Place retrieved: {place.name}")
        except Place.DoesNotExist:
            logger.error(f"Place not found: place_id={place_id}")
            raise ValueError("Place not found")
    else:
        form_data['place'] = "Custom Location"

    return dt, utc_dt, jd, lat, lon, form_data, sunrise, sunset