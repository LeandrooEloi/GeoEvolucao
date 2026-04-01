# -*- coding: utf-8 -*-

try:
    import ee
except ImportError:
    ee = None

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsDistanceArea,
    QgsGeometry,
    QgsWkbTypes,
)


def _require_ee():
    if ee is None:
        raise RuntimeError(
            'A biblioteca earthengine-api nao esta instalada no Python do QGIS.'
        )


def calcular_area_ha(geom, source_crs, transform_context):
    distance_area = QgsDistanceArea()
    distance_area.setSourceCrs(source_crs, transform_context)
    distance_area.setEllipsoid('WGS84')
    area_m2 = distance_area.measureArea(geom)
    return area_m2 / 10000.0


def qgs_geometry_to_ee_geometry(geom, source_crs, transform_context):
    _require_ee()

    if geom is None or geom.isEmpty():
        raise RuntimeError('Geometria vazia.')

    geom_4326 = QgsGeometry(geom)

    destino = QgsCoordinateReferenceSystem('EPSG:4326')
    if source_crs != destino:
        transformer = QgsCoordinateTransform(source_crs, destino, transform_context)
        geom_4326.transform(transformer)

    if QgsWkbTypes.geometryType(geom_4326.wkbType()) != QgsWkbTypes.PolygonGeometry:
        raise RuntimeError('A geometria precisa ser poligonal.')

    if geom_4326.isMultipart():
        multi = geom_4326.asMultiPolygon()
        coords = []

        for polygon in multi:
            if not polygon:
                continue

            rings = []
            for ring in polygon:
                ring_coords = [[pt.x(), pt.y()] for pt in ring]
                if ring_coords:
                    rings.append(ring_coords)

            if rings:
                coords.append(rings)

        if not coords:
            raise RuntimeError('Nao foi possivel converter a geometria multipoligonal.')

        return ee.Geometry.MultiPolygon(coords)

    polygon = geom_4326.asPolygon()
    if not polygon:
        raise RuntimeError('Nao foi possivel converter a geometria poligonal.')

    rings = []
    for ring in polygon:
        ring_coords = [[pt.x(), pt.y()] for pt in ring]
        if ring_coords:
            rings.append(ring_coords)

    if not rings:
        raise RuntimeError('Nao foi possivel converter os aneis da geometria.')

    return ee.Geometry.Polygon(rings)