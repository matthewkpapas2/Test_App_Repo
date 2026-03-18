
from RMParserFramework.rmParser import RMParser
from RMUtilsFramework.rmLogging import log
from RMUtilsFramework.rmTimeUtils import *
import json
import urllib2
from email.utils import parsedate_tz
import calendar
import time


class Weatherlink(RMParser):
    parserName = "Davis WeatherLink v2"
    parserDescription = "Davis Weatherlink.com Weather Service (v2 API)"
    parserInterval = 6 * 3600
    parserForecast = False
    parserHistorical = True
    parserEnabled = True
    parserDebug = False
    params = {
        "StationId": "218119",
        "APIKey": "",
        "APISecret": ""
    }

    def toCelsius(self, tempF):
        return (tempF - 32) * 5 / 9

    def perform(self):
        station_id = self.getParamAsString(self.params.get("StationId"))
        api_key = self.getParamAsString(self.params.get("APIKey"))
        api_secret = self.getParamAsString(self.params.get("APISecret"))

        if not station_id:
            self.lastKnownError = "Missing Station ID"
            log.error(self.lastKnownError)
            return False
        if not api_key:
            self.lastKnownError = "Missing API Key"
            log.error(self.lastKnownError)
            return False
        if not api_secret:
            self.lastKnownError = "Missing API Secret"
            log.error(self.lastKnownError)
            return False

        url = "https://api.weatherlink.com/v2/current/%s?api-key=%s" %(station_id, api_key)

        request = urllib2.Request(url)
        request.add_header("X-Api-Secret", api_secret)

        try:
            response = urllib2.urlopen(request)

            data = json.load(response)
        except Exception as e:
            self.lastKnownError = "Error fetching data: %s" % str(e)
            log.error(self.lastKnownError)
            return False

        try:
            device = data["sensors"][0]
            values = device["data"][0]
            timestamp = values["ts"]
        except Exception as e:
            self.lastKnownError = "Invalid data format: %s" % str(e)
            log.error(self.lastKnownError)
            return False

        temperature_C = values.get("temp", None)
        if temperature_C is not None:
            self.addValue(RMParser.dataType.TEMPERATURE, timestamp, temperature_C)

        temp_min_F = values.get("temp_low_day", None)
        temp_max_F = values.get("temp_high_day", None)
        if temp_min_F is not None:
            self.addValue(RMParser.dataType.MINTEMP, timestamp, self.toCelsius(temp_min_F))
        if temp_max_F is not None:
            self.addValue(RMParser.dataType.MAXTEMP, timestamp, self.toCelsius(temp_max_F))

        RH = values.get("hum", None)
        RH_min = values.get("hum_low_day", None)
        RH_max = values.get("hum_high_day", None)
        if RH is not None:
            self.addValue(RMParser.dataType.RH, timestamp, RH)
        if RH_min is not None:
            self.addValue(RMParser.dataType.MINRH, timestamp, RH_min)
        if RH_max is not None:
            self.addValue(RMParser.dataType.MAXRH, timestamp, RH_max)

        wind_mph = values.get("wind_speed_last", None)
        if wind_mph is not None:
            wind_mps = wind_mph * 0.44704
            self.addValue(RMParser.dataType.WIND, timestamp, wind_mps)

        rain_in = values.get("rain_day", None)
        if rain_in is not None:
            rain_mm = rain_in * 25.4
            self.addValue(RMParser.dataType.RAIN, timestamp, rain_mm)

        rain_rate_in_per_hr = values.get("rain_rate_last", 0)
        if rain_rate_in_per_hr > 0:
            if rain_rate_in_per_hr <= 0.098:
                self.addValue(RMParser.dataType.CONDITION, timestamp, RMParser.conditionType.LightRain)
            elif rain_rate_in_per_hr <= 0.39:
                self.addValue(RMParser.dataType.CONDITION, timestamp, RMParser.conditionType.RainShowers)
            else:
                self.addValue(RMParser.dataType.CONDITION, timestamp, RMParser.conditionType.HeavyRain)

        pressure_in = values.get("bar_sea_level", None)
        if pressure_in is not None:
            pressure_kPa = pressure_in * 3.3864
            self.addValue(RMParser.dataType.PRESSURE, timestamp, pressure_kPa)

        dewpoint_C = values.get("dew_point", None)
        if dewpoint_C is not None:
            self.addValue(RMParser.dataType.DEWPOINT, timestamp, dewpoint_C)

        log.info("WeatherLink v2 data parsed successfully.")
        return True

    def getParamAsString(self, param):
        try:
            param = param.strip()
        except Exception:
            return None
        return param if param else None


if __name__ == "__main__":
    p = Weatherlink()
    p.perform()
