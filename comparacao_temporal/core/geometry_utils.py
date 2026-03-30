import ee
import json

def qgis_geometry_to_ee(qgs_geometry):
    geojson = json.loads(qgs_geometry.asJson())
    return ee.Geometry(geojson)