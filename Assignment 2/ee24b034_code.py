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

    result = {}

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
                if not temp_str.strip():
                    # If temperature entry is empty
                    continue
                try:
                    temperature = float(temp_str)
                except ValueError:
                    # Skip rows with invalid temperature data
                    continue

                # Update hottest or coldest temperatures
                if 'hottest' in result:
                    maxtemp = result['hottest']['temperature']
                    if temperature > maxtemp:
                        result['hottest']['temperature'] = temperature
                        result['hottest']['date'] = year_month
                else:
                    result['hottest'] = {'temperature': temperature, 'date': year_month}

                if 'coldest' in result:
                    mintemp = result['coldest']['temperature']
                    if temperature < mintemp:
                        result['coldest']['temperature'] = temperature
                        result['coldest']['date'] = year_month
                else:
                    result['coldest'] = {'temperature': temperature, 'date': year_month}

    return result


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

    # For calculating the seasonal average
    n = 0
    sum = 0

    if season not in ['summer', 'winter', 'spring', 'fall']:
        # Invalid
        return {}

    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            # Check if this row matches our city
            if row['City'] == city_name:
                date_str = row['dt']
                # Get month number of the row
                month = int(date_str[5:7]) 
                # YYYY-MM-DD
                # 0123456789
                
                # Get temperature, handle missing values
                temp_str = row['AverageTemperature']
                if not temp_str.strip():
                    # If temperature string is empty
                    continue
                try:
                    temperature = float(temp_str)
                except ValueError:
                    # Skip rows with invalid temperature data
                    continue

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
                                    

    if n == 0:
        # No entries present
        return {}
    else:
        return {
            'city': city_name,
            'season': season,
            'average_temperature': sum/n
        }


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
    decade1 = decade1 // 10 * 10 # turns 1985 to 1980
    decade2 = decade2 // 10 * 10
    # For calculating average of decade 1 and decade 2 respectively
    n1 = 0
    n2 = 0
    sum1 = 0
    sum2 = 0

    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            # Check if this row matches our city
            if row['City'] == city_name:
                date_str = row['dt']
                # Get year number
                year = int(date_str[0:4]) 
                # YYYY-MM-DD
                # 0123456789
                
                # Get temperature, handle missing values
                temp_str = row['AverageTemperature']
                if not temp_str.strip(): 
                    # If temperature entry is empty
                    continue
                try:
                    temperature = float(temp_str)
                except ValueError:
                    # Skip rows with invalid temperature data
                    continue

                if decade1 <= year < decade1 + 10:
                    n1 += 1
                    sum1 += temperature
                if decade2 <= year < decade2 + 10:
                    n2 += 1
                    sum2 += temperature

    if n1 == 0 or n2 == 0:
        return {}

    avg1 = sum1 / n1
    avg2 = sum2 / n2

    # If difference between temperatures is less than threshold, then it is considered stable
    threshold = 2.0 # Must be a +ve value

    trend = ''
    if avg2 > avg1 + threshold:
        trend = 'warming'
    elif avg1 > avg2 + threshold:
        trend = 'cooling'
    else:
        trend = 'stable'

    return {
        'city': city_name,
        'decade1': {'period': str(decade1)+'s', 'avg_temp': avg1, 'data_points': n1},
        'decade2': {'period': str(decade2)+'s', 'avg_temp': avg2, 'data_points': n2},
        'difference': abs(avg1 - avg2),
        'trend': trend
    }


def get_all_averages(filename):
    """
    Go through the whole file and return the average of each city individually

    Parameters:
    filename (str): Path to the CSV file
    
    Returns:
    dict { "[city_name]" : dict {"country_name": str, "avg_temp": float, "data_points": int} }
    """
    city_averages = {}

    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            city = row['City']
            country = row['Country']
            
            # Get temperature, handle missing values
            temp_str = row['AverageTemperature']
            if not temp_str.strip():
                # If temperature entry is empty
                continue
            try:
                temperature = float(temp_str)
            except ValueError:
                # Skip rows with invalid temperature data
                continue

            if city in city_averages:
                city_averages[city]["avg_temp"] += temperature
                city_averages[city]["data_points"] += 1
            else:
                city_averages[city] = {"country_name": country, "avg_temp": temperature, "data_points": 1}

        for city in city_averages:
            sum = city_averages[city]["avg_temp"]
            n = city_averages[city]["data_points"]
            city_averages[city]["avg_temp"] = sum/n

        return city_averages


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
    city_averages = get_all_averages(filename)
    similar_cities = []

    if target_city not in city_averages:
        return {}

    target_average = city_averages[target_city]["avg_temp"]
    for city in city_averages:
        city_average = city_averages[city]["avg_temp"]
        if city != target_city and -abs(tolerance) <= target_average - city_average <= abs(tolerance):
            country = city_averages[city]["country_name"]
            similar_cities.append({
                'city': city,
                'country': country,
                'avg_temp': city_average,
                'difference': abs(target_average - city_average)
            })
    
    return {
        'target_city': target_city,
        'target_avg_temp': target_average,
        'similar_cities': similar_cities,
        'tolerance': tolerance
    }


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
    CSV Format Details:
    In the CSV file, all the dates are given in ascending order. Some data for some dates is missing,
    but every single date for a given city is in ascending order

    Moving average implementation:
    Say window_size = 5, and data for a few years is missing. Say we have data for: 2000 2001 2003 2004 2007 2009
    Then, moving average will be = Mean temperature of the years: 2000, 2001, 2003, 2004, 2007
    The "year" of the moving average (to be put in the moving_averages dict) will be: (2000 + 2007) // 2
    The next moving average will be = Mean temperature of: 2001, 2003, 2004, 2007, 2009
    And the year will be (2001 + 2009) // 2, And so on

    Note: The temperature of a year will be the average temperature of all the months of that year
    This yearly average is stored in the dict raw_annual data
    The moving average, along with the year of the moving average window as defined above is stored in moving_averages

    Slope Analysis Implementation:
    The slope is taken between the first and last MOVING average (from moving_averages dict)
    That is, slope = (last_moving_avg_temp - first_moving_avg_temp) / (last_moving_avg_year - first_moving_avg_year)
    Note that slope here is a signed quantity. Positive if increasing, negative if decreasing

    Warming/Cooling Trends Implementation:
    MOVING averages from moving_averages dict used for this.
    The rate is the absolute value of slope calculated from the two endpoints
    """

    raw_annual_data = {}
    moving_averages = {}
    overall_slope = 0
    warming_periods = []
    cooling_periods = []

    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)

        # The following variables are to calculate the raw yearly averages for the raw_annual_data dict.
        current_year = -1 # Year, whose average temperature we are calculating
        temp_sum_current_year = 0
        n_months_current_year = 0

        # The following variables are to calculate the moving average of yearly temperatures
        temp_mvsum = 0
        mvsum_years = []  # The years that are added for this current moving sum (mvsum)
        current_mv_year = -1

        # The following are the overall first and last years (moving average (mv) years) encountered in the data
        # Used for calculating overall_slope
        first_mv_year = -1
        last_mv_year = -1

        # The following variables are to analyse warming and cooling trends
        isWarming = False
        isCooling = False
        trend_start_mv_year = -1
        trend_end_mv_year = -1

        for row in reader:
            # If the city doesn't match, ignore
            if row['City'] != city_name:
                continue

            # To get the year of the row as an int
            date_str = row['dt']
            row_year = int(date_str[0:4])
            
            # Get temperature, handle missing values
            temp_str = row['AverageTemperature']
            # If the temperature data entry is empty, ignore
            if not temp_str.strip():
                continue

            try:
                temp = float(temp_str)
            except ValueError:
                # If temperature entry is invalid, ignore this row
                continue

            # We have a valid temperature entry

            if current_year == -1:
                # First row encountered: set initial conditions
                current_year = row_year
            if row_year == current_year:
                # Add current row temp to temp_sum_current_year and update n_months_current_year
                temp_sum_current_year += temp
                n_months_current_year += 1
                continue

            # Found a row, whose year is not the same as the current_year, whose average we are
            # calculating. This means that all the entries of current_year have been seen and we
            # can calculate the yearly average temperature

            def calculate_yearly_average():
                average = temp_sum_current_year/n_months_current_year
                raw_annual_data[str(current_year)] = average
                # Use the yearly average of this year to update the moving average and store that
                calculate_moving_average()


            def calculate_moving_average():
                nonlocal temp_mvsum, mvsum_years, current_mv_year
                nonlocal first_mv_year, last_mv_year

                # Calculate new moving average given this years average temperature:
                temp_mvsum += raw_annual_data[str(current_year)]
                mvsum_years.append(current_year)
                # Remove the oldest year to make way for the newest year in the moving sum
                while (len(mvsum_years) > window_size):
                    temp_mvsum -= raw_annual_data[str(mvsum_years.pop(0))] # Subtract from temp_mvsum AND remove from mvsum_years

                # In the beginning the size of mvsum_years will be 1, 2, 3... before it reaches window_size.
                # This is to ignore it if thats the case
                if len(mvsum_years) != window_size:
                    return

                # Calculate the moving average and store it
                current_mv_year = (mvsum_years[0] + mvsum_years[-1]) // 2
                moving_averages[str(current_mv_year)] = temp_mvsum / window_size

                # Keep track of the first and last moving average encountered.
                # Useful for finding the overall slope
                if first_mv_year == -1:
                    # First mv_year encountrered
                    first_mv_year = current_mv_year
                # Could be the last one, so just in case:
                last_mv_year = current_mv_year

                # Use the current moving average to track trends.
                analyze_trends()

            def analyze_trends():
                nonlocal isWarming, isCooling, trend_start_mv_year, trend_end_mv_year

                # The following code is to analyse warming/cooling trends
                if trend_end_mv_year == -1:
                    # Initial condition.
                    trend_end_mv_year = current_mv_year
                else:
                    # Figure out the trend by comparing the temperature at trend_end_mv_year and current_mv_year
                    trend_end_mv_temp = moving_averages[str(trend_end_mv_year)]

                    if not isCooling and not isWarming:
                        # Initial condition.
                        if moving_averages[str(current_mv_year)] > trend_end_mv_temp:
                            isWarming = True
                        else:
                            isCooling = True
                        trend_start_mv_year = trend_end_mv_year
                        trend_end_mv_year = current_mv_year
                        
                    elif moving_averages[str(current_mv_year)] > trend_end_mv_temp and isCooling or\
                        moving_averages[str(current_mv_year)] < trend_end_mv_temp and isWarming:
                        # If the trend was cooling before, its warming now
                        # If the trend was warming before, its cooling now

                        # Save the old trend data
                        # Data is only saved when the trend changes
                        rate = (moving_averages[str(trend_end_mv_year)] - moving_averages[str(trend_start_mv_year)])\
                                /(trend_end_mv_year - trend_start_mv_year)
                        rate = abs(rate)
                        if isWarming:
                            warming_periods.append({'start': trend_start_mv_year, 'end': trend_end_mv_year, 'rate': rate})
                        elif isCooling:
                            cooling_periods.append({'start': trend_start_mv_year, 'end': trend_end_mv_year, 'rate': rate})

                        # Since the trend has reversed, the variables should reflect that
                        trend_start_mv_year = trend_end_mv_year
                        trend_end_mv_year = current_mv_year
                        # Reverse the trend
                        isCooling = not isCooling
                        isWarming = not isWarming
                    else:
                        # The trend continues ... 
                        # If it was warming, its still warming
                        # If it was cooling, its still cooling.
                        trend_end_mv_year = current_mv_year


            # Calculate the yearly average and any further calculations that depend on the yearly average
            calculate_yearly_average()

            # Wrap things up, and initialize variables to calculate the average of the next year
            current_year = row_year
            temp_sum_current_year = temp
            n_months_current_year = 1

    # All the rows have been read

    # Calculate yearly average one last time. Usually its only calculated when the year changes so, we need to force it
    # this time.
    calculate_yearly_average()

    # Save last trend. Because trends are only saved when the trends change. There is no more data left so, to save
    # this trend, we need to force a save
    rate = (moving_averages[str(trend_end_mv_year)] - moving_averages[str(trend_start_mv_year)])\
            /(trend_end_mv_year - trend_start_mv_year)
    rate = abs(rate)
    if isWarming:
        warming_periods.append({'start': trend_start_mv_year, 'end': trend_end_mv_year, 'rate': rate})
    elif isCooling:
        cooling_periods.append({'start': trend_start_mv_year, 'end': trend_end_mv_year, 'rate': rate})

    # Calculate overall slope
    overall_slope = (moving_averages[str(last_mv_year)] - moving_averages[str(first_mv_year)])\
                    /(last_mv_year - first_mv_year)

    # Done!
    return {'city': city_name,
            'raw_annual_data': raw_annual_data,
            'moving_averages': moving_averages,
            'trend_analysis': {
                'overall_slope': overall_slope,
                'warming_periods': warming_periods,
                'cooling_periods': cooling_periods
                }
            }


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