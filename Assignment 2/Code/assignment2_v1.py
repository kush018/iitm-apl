# Implement the functions defined below to form a useful 
# set of library functions.  Sometimes also called 
# an Application Programming Interface or API

import csv

# The two functions below are given as useful examples to start with
def get_city_temperatures(filename, city_name):
    """
    Extract temperature data for a specific city from CSV file.
    
    Parameters:
    filename (str): Path to the CSV file
    city_name (str): Name of the city to extract data for
    
    Returns:
    dict: Dictionary mapping 'YYYY-MM' to temperature (float)
          Returns empty dict if city not found
    """
    temperature_data = {}
    
    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            # Check if this row matches our city
            if row['City'] == city_name:
                # Extract year-month from date (format: 1849-01-01 -> 1849-01)
                date_str = row['dt']
                year_month = date_str[:7]  # Take first 7 characters (YYYY-MM)
                
                # Get temperature, handle missing values
                temp_str = row['AverageTemperature']
                if temp_str and temp_str.strip():  # Check if not empty
                    try:
                        temperature = float(temp_str)
                        temperature_data[year_month] = temperature
                    except ValueError:
                        # Skip rows with invalid temperature data
                        continue
    
    return temperature_data


def get_available_cities(filename, limit=None):
    """
    Get list of unique cities in the dataset.
    
    Parameters:
    filename (str): Path to the CSV file
    limit (int): Maximum number of cities to return (None for all)
    
    Returns:
    list: List of unique city names
    """
    cities = set()
    
    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            cities.add(row['City'])
            if limit and len(cities) >= limit:
                break
    
    return sorted(list(cities))

# =============================================================================
# ASSIGNMENT: Build a Temperature Data API
# =============================================================================
# Students should implement these 5 functions to create a complete API

def find_temperature_extremes(filename, city_name):
    """
    Find the hottest and coldest months on record for a city.
    
    Parameters:
    filename (str): Path to the CSV file
    city_name (str): Name of the city
    
    Returns:
    dict: {
        'hottest': {'date': 'YYYY-MM', 'temperature': float},
        'coldest': {'date': 'YYYY-MM', 'temperature': float}
    }
    
    """
    city_temperatures = get_city_temperatures(filename, city_name)
    if not city_temperatures:
        # if city doesnt exist
        return {}
    
    mintemp = 10000 # very large value
    mindate = ''
    maxtemp = -10000 # very small value
    maxdate = ''

    for date, temperature in city_temperatures.items():
        if temperature > maxtemp:
            maxtemp = temperature
            maxdate = date
        if temperature < mintemp:
            mintemp = temperature
            mindate = date

    # YYYY-MM-DD
    # 0123456789
    return {'hottest': {'date': maxdate, 'temperature': maxtemp},
            'coldest': {'date': mindate, 'temperature': mintemp}}

def get_seasonal_averages(filename, city_name, season):
    """
    Calculate average temperature for a specific season across all years.
    Never mind that Chennai only has Hot, Hotter and Hottest...
    
    Parameters:
    filename (str): Path to the CSV file
    city_name (str): Name of the city
    season (str): 'spring', 'summer', 'fall', or 'winter'
    
    Returns:
    dict: {
        'city': str,
        'season': str,
        'average_temperature': float
    }
        
    Assume: Spring = Mar,Apr,May; Summer = Jun,Jul,Aug; 
          Fall = Sep,Oct,Nov; Winter = Dec,Jan,Feb
    """
    city_temperatures = get_city_temperatures(filename, city_name)
    if not city_temperatures or season not in ['spring', 'summer', 'fall', 'winter']:
        return {}
    n = 0
    sum = 0
    # YYYY-MM
    # 0123456789
    for date, temperature in city_temperatures.items():
        month = int(date[5:7])
        if month in [3, 4, 5] and season == 'spring':
            n += 1
            sum += temperature
        elif month in [6, 7, 8] and season == 'summer':
            n += 1
            sum += temperature
        elif month in [9, 10, 11] and season == 'fall':
            n += 1
            sum += temperature
        elif month in [12, 1, 2] and season == 'winter':
            n += 1
            sum += temperature
    if n > 0:
        return {'city': city_name, 'season': season, 'average_temperature': sum/n}
    else:
        return {}
    


def compare_decades(filename, city_name, decade1, decade2):
    """
    Compare average temperatures between two decades for a city.
    
    Parameters:
    filename (str): Path to the CSV file
    city_name (str): Name of the city
    decade1 (int): First decade (e.g., 1980 for 1980s)
    decade2 (int): Second decade (e.g., 2000 for 2000s)
    
    Returns:
    dict: {
        'city': str,
        'decade1': {'period': '1980s', 'avg_temp': float, 'data_points': int},
        'decade2': {'period': '2000s', 'avg_temp': float, 'data_points': int},
        'difference': float,
        'trend': str  # 'warming', 'cooling', or 'stable'
    }
    
    """
    city_temperatures = get_city_temperatures(filename, city_name)
    if not city_temperatures:
        return {}
    if not (decade1 % 10 == 0 and decade2 % 10 == 0):
        return {}
    n1 = 0
    sum1 = 0
    n2 = 0
    sum2 = 0
    # yyyy-mm
    # 0123456
    for date, temperature in city_temperatures.items():
        year = int(date[0:4])
        if 0 <= year - decade1 <= 9:
            n1 += 1
            sum1 += temperature
        if 0 <= year - decade2 <= 9:
            n2 += 1
            sum2 += temperature
    if n1 == 0 or n2 == 0:
        return {}
    avg1 = sum1/n1
    avg2 = sum2/n2
    diff = abs(avg1 - avg2)
    trend = 'stable'
    threshold = 1
    if avg2 - avg1 > threshold:
        trend = 'warming'
    if avg2 - avg1 < -threshold:
        trend = 'cooling'
    return {'city': city_name, 
            'decade1': {'period': str(year)+'s', 'avg_temp': avg1, 'data_points': n1},
            'decade2': {'period': str(year)+'s', 'avg_temp': avg2, 'data_points': n2},
            'difference': diff,
            'trend': trend}

def get_country(filename, city):
    """
    Find the country of the target city

    Parameters:
    filename (str): Path to the CSV file
    city (str): Reference city name

    Returns:
    str: The country

    Returns empty string if city not found
    """

    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            # Check if this row matches our city
            if row['City'] == city:
                if row['Country'].strip != '':
                    return row['Country']
    
    return ''


def get_average(filename, city):
    """
    Find the average temperature of the target city

    Parameters:
    filename (str): Path to the CSV file
    city (str): Reference city name

    Returns:
    dict: {
        'country': str,
        'city': str,
        'average_temperature': float
    }

    Returns empty dict if city not found
    """

    city_temperatures = get_city_temperatures(filename, city)
    if not city_temperatures:
        return {}
    n = 0
    sum = 0
    for date, temperature in city_temperatures.items():
        n += 1
        sum += temperature
    return {'city': city, 'average_temperature': sum/n} 


def find_similar_cities(filename, target_city, tolerance=2.0):
    """
    Find cities with similar average temperatures to the target city.
    
    Parameters:
    filename (str): Path to the CSV file
    target_city (str): Reference city name
    tolerance (float): Temperature difference threshold in °C
    
    Returns:
    dict: {
        'target_city': str,
        'target_avg_temp': float,
        'similar_cities': [
            {'city': str, 'country': str, 'avg_temp': float, 'difference': float}
        ],
        'tolerance': float
    }
    
    """
    result = get_average(filename, target_city)
    if not result:
        return {} # target city doesnt exist
    target_avg = result['average_temperature']

    similar_cities = []
    cities = get_available_cities(filename)
    for city in cities:
        result = get_average(filename, city)
        if result:
            avg = result['average_temperature']
            if abs(avg - target_avg) < abs(tolerance):
                similar_cities.append({'city': city,
                                       'country': get_country(filename, city),
                                       'avg_temp': avg,
                                       'difference': abs(avg - target_avg)})
    return {'target_city': target_city,
            'target_avg_temp': target_avg,
            'similar_cities': similar_cities,
            'tolerance': tolerance}


def get_temperature_trends(filename, city_name, window_size=5):
    """
    Calculate temperature trends using moving averages and identify patterns.
    
    Parameters:
    filename (str): Path to the CSV file
    city_name (str): Name of the city
    window_size (int): Number of years for moving average calculation
    
    Returns:
    dict: {
        'city': str,
        'raw_annual_data': {'YYYY': float},  # Annual averages
        'moving_averages': {'YYYY': float},  # Moving averages
        'trend_analysis': {
            'overall_slope': float,  # °C per year
            'warming_periods': [{'start': year, 'end': year, 'rate': float}],
            'cooling_periods': [{'start': year, 'end': year, 'rate': float}]
        }
    }
    """

    """
    Characterise moving average using the last year in the window
    """ 
    city_temperatures = get_city_temperatures(filename, city_name)
    pass


# =============================================================================
# TESTING CODE 
# =============================================================================

def test_api_functions():
    """
    Test all API functions with sample data.
    """
    filename = 'temperature_data.csv'
    test_city = 'Madras'
    
    print("Testing Temperature Data API")
    print("=" * 40)
    
    # Test basic function
    temps = get_city_temperatures(filename, test_city)
    print(f"Basic function: Found {len(temps)} temperature records")
    
    # Test extremes
    extremes = find_temperature_extremes(filename, test_city)
    print(f"Extremes: Hottest = {extremes['hottest']['temperature']}°C")
    
    # Test seasonal averages
    summer_avg = get_seasonal_averages(filename, test_city, 'summer')
    print(f"Seasonal: Summer average = {summer_avg['average_temperature']:.1f}°C")
    
    # Test decade comparison
    comparison = compare_decades(filename, test_city, 1980, 2000)
    print(f"Decades: Temperature change = {comparison['difference']:.2f}°C")
    
    # Test similar cities
    similar = find_similar_cities(filename, test_city, tolerance=3.0)
    print(f"Similar cities: Found {len(similar['similar_cities'])} matches")
    
    # Test trends
    trends = get_temperature_trends(filename, test_city)
    print(f"Trends: Overall slope = {trends['trend_analysis']['overall_slope']:.4f}°C/year")


if __name__ == "__main__":
    test_api_functions()