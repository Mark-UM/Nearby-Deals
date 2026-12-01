"""WGS84 latitude/longitude; spherical great-circle distance in kilometers."""
import math

EARTH_RADIUS_KM = 6371.0088
RADIUS_KM = 5.0


def haversine_km(lat1, lng1, lat2, lng2):
    """Do not round before applying the inclusive 5 km eligibility boundary."""
    lat1, lng1, lat2, lng2 = map(math.radians, (lat1, lng1, lat2, lng2))
    dlat, dlng = lat2 - lat1, lng2 - lng1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return EARTH_RADIUS_KM * (2 * math.atan2(math.sqrt(max(0, min(1, a))), math.sqrt(max(0, 1 - a))))


def within_radius(distance_km):
    return distance_km <= RADIUS_KM
