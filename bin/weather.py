"""Open-Meteo forecast. Only the configured city coordinates leave this device."""
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
import theme

LOCATION = theme.BASE / 'weather.json'
DEFAULT = {'name':'Den Haag', 'latitude':52.08, 'longitude':4.31}

def request(host, endpoint, **params):
    url = f'https://{host}.open-meteo.com/v1/{endpoint}?' + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=7) as response:
        return json.load(response)

def conditions(code):
    if code in (0,1,2,3):
        return ['Clear','Mostly clear','Partly cloudy','Overcast'][code]
    if code in (45,48): return 'Fog'
    if code in (56,57,66,67): return 'Freezing rain'
    if code in (51,53,55): return 'Drizzle'
    if code in (61,63,65): return 'Rain'
    if code in (80,81,82): return 'Showers'
    if code in (71,73,75,77,85,86): return 'Snow'
    if code in (95,96,99): return 'Thunderstorms'
    return 'Unknown'

def forecast(city):
    data = request('api','forecast', latitude=city['latitude'], longitude=city['longitude'],
        timezone='auto', forecast_days=4,
        current='is_day,temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m',
        daily='weather_code,temperature_2m_min,temperature_2m_max,precipitation_probability_max')
    now, days = data['current'], data['daily']
    return dict(night=now.get('is_day')==0, city=city['name'], time=now['time'][-5:], temp=round(now['temperature_2m']),
        feels=round(now['apparent_temperature']), humidity=now['relative_humidity_2m'],
        wind=round(now['wind_speed_10m']), summary=conditions(now['weather_code']),
        days=[dict(day='Today' if i==0 else dt.date.fromisoformat(date).strftime('%a'),
            summary=conditions(days['weather_code'][i]), rain=days['precipitation_probability_max'][i],
            low=round(days['temperature_2m_min'][i]), high=round(days['temperature_2m_max'][i]))
            for i,date in enumerate(days['time'])])

if __name__=='__main__':
    try:
        if len(sys.argv)>1:
            result=request('geocoding-api','search',name=' '.join(sys.argv[1:]),count=1)['results'][0]
            city={k:result[k] for k in DEFAULT}
            city['name']+=' · '+result.get('country_code','')
            theme.atomic(LOCATION,json.dumps(city))
            print('Weather location saved',city['name'])
        else:
            print(json.dumps(forecast(theme.read_json(LOCATION,DEFAULT))))
    except (OSError,ValueError,TypeError,KeyError,IndexError):
        print(json.dumps({'error':'Weather unavailable. Check your connection or city.'}))
        sys.exit(1)
