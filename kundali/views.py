import re
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Place, Chart
import swisseph as swe
from datetime import datetime, timedelta
import pytz
import math
import logging
from .calculation_data import *
from .utils import validate_input

# Set up logging
logger = logging.getLogger(__name__)

def generate_details(request):
    """Main view to generate horoscope details and save chart."""
    form_data = {}
    error_message = None

    if request.method == 'POST':
        form_data = {
            'name': request.POST.get('name', ''),
            'dob': request.POST.get('dob', ''),
            'tob': request.POST.get('tob', ''),
            'gender': request.POST.get('gender', ''),
            'place_id': request.POST.get('place_id', ''),
            'latitude': request.POST.get('latitude', ''),
            'longitude': request.POST.get('longitude', '')
        }
        logger.debug(f"Form data received: {form_data}")

        try:
            # Validate and parse input
            dt, utc_dt, jd, lat, lon, form_data, sunrise, sunset = validate_input(form_data)
            logger.debug("Input validation completed")

            # Save chart
            try:
                place = Place.objects.get(id=form_data['place_id'])
                dob_date = dt.date()
                tob_time = dt.time()
                chart = Chart.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    username=request.user.name if request.user.is_authenticated else "Anonymous User",
                    name=form_data['name'],
                    dob=dob_date,
                    tob=tob_time,
                    gender=form_data['gender'],
                    place=place,
                    latitude=lat,
                    longitude=lon
                )
                logger.debug(f"Chart saved: {chart}")
            except Exception as e:
                logger.error(f"Error saving chart: {str(e)}")
                raise ValueError(f"Error saving chart: {str(e)}")

            # Calculate houses and ascendant for KP chart
            houses, ascendant_rashi, ayanamsa_deg, ayanamsa_min, ayanamsa_sec, house_data = calculate_houses_and_ascendant(jd, lat, lon)

            # Calculate D-1 house data
            d1_house_data = calculate_d1_house_data(ascendant_rashi)

            # Calculate planet positions
            planet_positions = calculate_planet_positions(jd, houses)
            for planet in planet_positions:
                house_data[planet['house']]['planets'].append({
                    'name': planet['name'],
                    'degree': planet['degree'],
                    'minutes': planet['minutes'],
                    'retrograde': planet['retrograde'],
                    'symbol': planet['symbol']
                })
                d1_house_num = (int(planet['pos'] // 30) - ZODIAC_SIGNS.index(ascendant_rashi) + 1) % 12
                if d1_house_num <= 0:
                    d1_house_num += 12
                d1_house_data[d1_house_num]['planets'].append({
                    'name': planet['name'],
                    'degree': planet['degree'],
                    'minutes': planet['minutes'],
                    'retrograde': planet['retrograde'],
                    'symbol': planet['symbol']
                })

            # Calculate KP cusps and significators
            kp_cusps = calculate_kp_cusps(houses)
            significators_list = calculate_significators(houses, planet_positions)
            kp_data = {
                'planets': planet_positions,
                'cusps': kp_cusps,
                'significators': significators_list
            }

            # Calculate aspects
            aspect_data = calculate_aspects(planet_positions, kp_cusps)

            # Calculate panchang
            panchang_data = calculate_panchang(jd, lat, lon, dt)
            panchang_data['ayanamsa'] = f"KP NEW - {ayanamsa_deg}° {ayanamsa_min}' {ayanamsa_sec}\""

            # Calculate dasha
            moon_pos = swe.calc_ut(jd, swe.MOON, flags=swe.FLG_SIDEREAL)[0][0]
            nakshatra_num = int(math.floor(moon_pos / (360 / 27)))
            nakshatra = NAKSHATRA_NAMES[nakshatra_num]
            nakshatra_deg = moon_pos % (360 / 27)
            dasha_data = calculate_dasha(dt, nakshatra, nakshatra_deg)

            logger.debug("Horoscope generation successful")
            planets_data = prepare_nakshatra_nadi_data(kp_data, house_data)

            return render(request, 'kundali/new_base_details.html', {
                'form_data': form_data,
                'panchang_data': panchang_data,
                'house_data': house_data,
                'ascendant_rashi': ascendant_rashi,
                'dasha_data': dasha_data,
                'kp_data': kp_data,
                'zodiac_signs': ZODIAC_SIGNS,
                'sunrise': sunrise.strftime('%H:%M:%S'),
                'sunset': sunset.strftime('%H:%M:%S'),
                'error_message': None,
                'd1_house_data': d1_house_data,
                'chart_id': chart.id,
                'planets_data': planets_data,
                'aspect_data': aspect_data,
                'today': datetime.now(pytz.timezone('Asia/Kolkata'))
            })

        except Exception as e:
            logger.error(f"Error generating horoscope: {str(e)}", exc_info=True)
            error_message = f"Error generating horoscope: {str(e)}"
            return render(request, 'kundali/chart.html', {
                'form_data': form_data,
                'error_message': error_message,
                'places': Place.objects.all()
            })

    logger.debug("Redirecting to input_chart")
    return redirect('input_chart')

def panchang_details(request):
    """View to display today's Panchang, Hora, Chaughadiya, and Muhurat."""
    places = Place.objects.all()
    panchang_data = None
    form_data = {}
    error_message = None

    if request.method == 'POST':
        form_data = {
            'place_id': request.POST.get('place_id', ''),
            'latitude': request.POST.get('latitude', ''),
            'longitude': request.POST.get('longitude', '')
        }
        try:
            dt = datetime.now(pytz.timezone('Asia/Kolkata'))
            _, _, jd, lat, lon, form_data, sunrise, sunset = validate_input(form_data, is_panchang=True)
            panchang_data = calculate_panchang(jd, lat, lon, dt)
            logger.debug("Panchang details generated successfully")
        except Exception as e:
            logger.error(f"Error generating panchang: {str(e)}")
            error_message = f"Error generating panchang: {str(e)}"

    return render(request, 'kundali/panchang_details.html', {
        'places': places,
        'panchang_data': panchang_data,
        'form_data': form_data,
        'error_message': error_message,
        'today': datetime.now(pytz.timezone('Asia/Kolkata'))
    })


def saved_charts(request):
    """View to display saved charts for authenticated user."""
    charts = Chart.objects.all()
    # if request.user.empcode==20361:
    #     charts = Chart.objects.all()
    # else:    
    #     charts = Chart.objects.filter(user=request.user)

    return render(request, 'kundali/saved_charts.html', {
        'charts': charts
    })

def view_chart(request, chart_id):
    """View to display details of a saved chart."""
    try:
        chart = Chart.objects.get(id=chart_id)
        # if not request.user.is_authenticated  or request.user.empcode != 20361:
        #     logger.error("Unauthorized chart access")
        #     return redirect('input_chart')
        
        form_data = {
            'name': chart.name,
            'dob': chart.dob.strftime("%Y-%m-%d"),
            'tob': chart.tob.strftime("%H:%M:%S"),
            'gender': chart.gender,
            'place_id': chart.place.id,
            'latitude': chart.latitude,
            'longitude': chart.longitude,
            'place': chart.place.name
        }
        
        dt, utc_dt, jd, lat, lon, form_data, sunrise, sunset = validate_input(form_data)
        houses, ascendant_rashi, ayanamsa_deg, ayanamsa_min, ayanamsa_sec, house_data = calculate_houses_and_ascendant(jd, lat, lon)
        d1_house_data = calculate_d1_house_data(ascendant_rashi) or {i: {'rashi': 'N/A', 'planets': []} for i in range(1, 13)}
        planet_positions = calculate_planet_positions(jd, houses)
        for planet in planet_positions:
            house_data[planet['house']]['planets'].append({
                'name': planet['name'],
                'degree': planet['degree'],
                'minutes': planet['minutes'],
                'retrograde': planet['retrograde'],
                'symbol': planet['symbol']
            })
            d1_house_num = (int(planet['pos'] // 30) - ZODIAC_SIGNS.index(ascendant_rashi) + 1) % 12
            if d1_house_num <= 0:
                d1_house_num += 12
            d1_house_data[d1_house_num]['planets'].append({
                'name': planet['name'],
                'degree': planet['degree'],
                'minutes': planet['minutes'],
                'retrograde': planet['retrograde'],
                'symbol': planet['symbol']
            })
        kp_cusps = calculate_kp_cusps(houses)
        significators_list = calculate_significators(houses, planet_positions)
        kp_data = {
            'planets': planet_positions,
            'cusps': kp_cusps,
            'significators': significators_list
        }
        aspect_data = calculate_aspects(planet_positions, kp_cusps)
        panchang_data = calculate_panchang(jd, lat, lon, dt)
        panchang_data['ayanamsa'] = f"KP NEW - {ayanamsa_deg}° {ayanamsa_min}' {ayanamsa_sec}\""
        moon_pos = swe.calc_ut(jd, swe.MOON, flags=swe.FLG_SIDEREAL)[0][0]
        nakshatra_num = int(math.floor(moon_pos / (360 / 27)))
        nakshatra = NAKSHATRA_NAMES[nakshatra_num]
        nakshatra_deg = moon_pos % (360 / 27)
        dasha_data = calculate_dasha(dt, nakshatra, nakshatra_deg)
        planets_data = prepare_nakshatra_nadi_data(kp_data, house_data)
        return render(request, 'kundali/base_details.html', {
            'form_data': form_data,
            'panchang_data': panchang_data,
            'house_data': house_data,
            'ascendant_rashi': ascendant_rashi,
            'dasha_data': dasha_data,
            'kp_data': kp_data,
            'zodiac_signs': ZODIAC_SIGNS,
            'sunrise': sunrise.strftime('%H:%M:%S'),
            'sunset': sunset.strftime('%H:%M:%S'),
            'error_message': None,
            'd1_house_data': d1_house_data,
            'chart_id': chart.id,
            'planets_data': planets_data,
            'aspect_data': aspect_data,
            'today': datetime.now(pytz.timezone('Asia/Kolkata'))
        })

    except Chart.DoesNotExist:
        logger.error(f"Chart not found: chart_id={chart_id}")
        return redirect('input_chart')


def input_chart(request):
    form_data = {}
    error_message = None
    places = Place.objects.all()

    if request.method == 'POST':
        form_data = {
            'name': request.POST.get('name', ''),
            'dob': request.POST.get('dob', ''),
            'tob': request.POST.get('tob', ''),
            'gender': request.POST.get('gender', ''),
            'place_id': request.POST.get('place_id', ''),
            'latitude': request.POST.get('latitude', ''),
            'longitude': request.POST.get('longitude', '')
        }

    return render(request, 'kundali/chart.html', {
        'form_data': form_data,
        'error_message': error_message,
        'places': places
    })

def add_place(request):
    if request.method == 'POST':
        name = request.POST.get('place_name')
        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')
        try:
            place = Place.objects.create(
                name=name,
                latitude=float(latitude),
                longitude=float(longitude)
            )
            return JsonResponse({'status': 'success', 'place_id': place.id, 'place_name': place.name})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)

def get_place_details(request, place_id):
    try:
        place = Place.objects.get(id=place_id)
        return JsonResponse({
            'latitude': place.latitude,
            'longitude': place.longitude
        })
    except Place.DoesNotExist:
        return JsonResponse({'error': 'Place not found'}, status=404)
    

def predictions(request, chart_id):
    try:
        chart = Chart.objects.get(id=chart_id)
        if not request.user.is_authenticated or (request.user.empcode != 20361 and chart.user != request.user):
            logger.error("Unauthorized chart access")
            return redirect('input_chart')
        
        form_data = {
            'name': chart.name,
            'dob': chart.dob.strftime("%Y-%m-%d"),
            'tob': chart.tob.strftime("%H:%M:%S"),
            'gender': chart.gender,
            'place_id': chart.place.id,
            'latitude': chart.latitude,
            'longitude': chart.longitude,
            'place': chart.place.name
        }
        
        dt, utc_dt, jd, lat, lon, form_data, sunrise, sunset = validate_input(form_data)
        houses, ascendant_rashi, ayanamsa_deg, ayanamsa_min, ayanamsa_sec, house_data = calculate_houses_and_ascendant(jd, lat, lon)
        d1_house_data = calculate_d1_house_data(ascendant_rashi) or {i: {'rashi': 'N/A', 'planets': []} for i in range(1, 13)}
        planet_positions = calculate_planet_positions(jd, houses)
        for planet in planet_positions:
            house_data[planet['house']]['planets'].append({
                'name': planet['name'],
                'degree': planet['degree'],
                'minutes': planet['minutes'],
                'retrograde': planet['retrograde'],
                'symbol': planet['symbol']
            })
            d1_house_num = (int(planet['pos'] // 30) - ZODIAC_SIGNS.index(ascendant_rashi) + 1) % 12
            if d1_house_num <= 0:
                d1_house_num += 12
            d1_house_data[d1_house_num]['planets'].append({
                'name': planet['name'],
                'degree': planet['degree'],
                'minutes': planet['minutes'],
                'retrograde': planet['retrograde'],
                'symbol': planet['symbol']
            })
        kp_cusps = calculate_kp_cusps(houses)
        significators_list = calculate_significators(houses, planet_positions)
        kp_data = {
            'planets': planet_positions,
            'cusps': kp_cusps,
            'significators': significators_list
        }
        panchang_data = calculate_panchang(jd, lat, lon, dt)
        # Clean tithi if it's a stringified list
        if isinstance(panchang_data['tithi'], str) and panchang_data['tithi'].startswith('['):
            import ast
            try:
                tithi_list = ast.literal_eval(panchang_data['tithi'])
                panchang_data['tithi'] = tithi_list[0] if tithi_list else 'N/A'
            except (ValueError, SyntaxError):
                panchang_data['tithi'] = 'N/A'
        logger.info(f"panchang_data.tithi: {panchang_data['tithi']}, type: {type(panchang_data['tithi'])}")
        
        # Calculate dasha_data
        moon_pos = swe.calc_ut(jd, swe.MOON, flags=swe.FLG_SIDEREAL)[0][0]
        nakshatra_num = int(math.floor(moon_pos / (360 / 27)))
        nakshatra = NAKSHATRA_NAMES[nakshatra_num]
        nakshatra_deg = moon_pos % (360 / 27)
        dasha_data = calculate_dasha(dt, nakshatra, nakshatra_deg)
        logger.info(f"dasha_data: {dasha_data}")
        
        return render(request, 'kundali/predictions.html', {
            'form_data': form_data,
            'panchang_data': panchang_data,
            'house_data': house_data,
            'ascendant_rashi': ascendant_rashi,
            'dasha_data': dasha_data,
            'kp_data': kp_data,
            'zodiac_signs': ZODIAC_SIGNS,
            'sunrise': sunrise.strftime('%H:%M:%S'),
            'sunset': sunset.strftime('%H:%M:%S'),
            'error_message': None,
            'd1_house_data': d1_house_data,
            'chart_id': chart.id,
            'today': datetime.now(pytz.timezone('Asia/Kolkata'))
        })
    except Chart.DoesNotExist:
        logger.error(f"Chart not found: chart_id={chart_id}")
        return redirect('input_chart')
    except Exception as e:
        logger.error(f"Error in predictions view: {str(e)}")
        return render(request, 'kundali/predictions.html', {
            'form_data': form_data,
            'panchang_data': panchang_data,
            'house_data': house_data,
            'ascendant_rashi': ascendant_rashi,
            'dasha_data': {'mahadasha': [], 'antardasha': [], 'pratyantardasha': []},
            'kp_data': kp_data,
            'zodiac_signs': ZODIAC_SIGNS,
            'sunrise': sunrise.strftime('%H:%M:%S') if sunrise else 'N/A',
            'sunset': sunset.strftime('%H:%M:%S') if sunset else 'N/A',
            'error_message': f"Error generating predictions: {str(e)}",
            'd1_house_data': d1_house_data,
            'chart_id': chart.id,
            'today': datetime.now(pytz.timezone('Asia/Kolkata'))
        })
    


def aspect_tables(request, chart_id):
    """View to display planet-to-planet and planet-to-cusp aspects for a chart."""
    try:
        chart = Chart.objects.get(id=chart_id)
        if not request.user.is_authenticated or (request.user.empcode != 20361 and chart.user != request.user):
            logger.error("Unauthorized chart access")
            return redirect('input_chart')

        # Prepare form data from the chart
        form_data = {
            'name': chart.name,
            'dob': chart.dob.strftime("%Y-%m-%d"),
            'tob': chart.tob.strftime("%H:%M:%S"),
            'gender': chart.gender,
            'place_id': chart.place.id,
            'latitude': chart.latitude,
            'longitude': chart.longitude,
            'place': chart.place.name
        }

        # Validate input and calculate necessary data
        dt, utc_dt, jd, lat, lon, form_data, sunrise, sunset = validate_input(form_data)
        houses, ascendant_rashi, ayanamsa_deg, ayanamsa_min, ayanamsa_sec, house_data = calculate_houses_and_ascendant(jd, lat, lon)
        planet_positions = calculate_planet_positions(jd, houses)
        kp_cusps = calculate_kp_cusps(houses)
        
        # Calculate aspects using calculate_aspects
        aspect_data = calculate_aspects(planet_positions, kp_cusps)
        
        # Prepare kp_data for the template
        kp_data = {
            'planets': planet_positions,
            'cusps': kp_cusps,
        }

        return render(request, 'kundali/aspect_tables.html', {
            'form_data': form_data,
            'aspect_data': aspect_data,
            'kp_data': kp_data,
            'chart_id': chart.id,
            'today': datetime.now(pytz.timezone('Asia/Kolkata'))
        })

    except Chart.DoesNotExist:
        logger.error(f"Chart not found: chart_id={chart_id}")
        return redirect('input_chart')
    except Exception as e:
        logger.error(f"Error in aspect_tables view: {str(e)}")
        return render(request, 'kundali/aspect_tables.html', {
            'form_data': form_data,
            'aspect_data': {'planet_to_planet': [], 'planet_to_cusp': []},
            'kp_data': {'planets': [], 'cusps': []},
            'error_message': f"Error generating aspect tables: {str(e)}",
            'chart_id': chart_id,
            'today': datetime.now(pytz.timezone('Asia/Kolkata'))
        })