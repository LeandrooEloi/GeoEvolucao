# -*- coding: utf-8 -*-

try:
    import ee
except ImportError:
    ee = None


def _require_ee():
    if ee is None:
        raise RuntimeError(
            'A biblioteca earthengine-api nao esta instalada no Python do QGIS.'
        )


def _colecao_sensor(sensor_nome):
    if sensor_nome == 'Sentinel-2':
        return {
            'collection': 'COPERNICUS/S2_SR_HARMONIZED',
            'scale': 10
        }

    if sensor_nome == 'Landsat 8':
        return {
            'collection': 'LANDSAT/LC08/C02/T1_L2',
            'scale': 30
        }

    raise RuntimeError(f'Sensor nao suportado: {sensor_nome}')


def _ndvi_sentinel(img):
    ndvi = img.normalizedDifference(['B8', 'B4']).rename('ndvi')
    return ndvi.copyProperties(img, ['system:time_start'])


def _ndvi_landsat8(img):
    red = img.select('SR_B4').multiply(0.0000275).add(-0.2)
    nir = img.select('SR_B5').multiply(0.0000275).add(-0.2)
    ndvi = nir.subtract(red).divide(nir.add(red)).rename('ndvi')
    return ndvi.copyProperties(img, ['system:time_start'])


def calcular_ndvi_medio_periodo(sensor_nome, data_inicio, data_fim, ee_geom):
    _require_ee()

    conf = _colecao_sensor(sensor_nome)

    collection = (
        ee.ImageCollection(conf['collection'])
        .filterBounds(ee_geom)
        .filterDate(data_inicio, data_fim)
    )

    if sensor_nome == 'Sentinel-2':
        collection = collection.filter(ee.Filter.lte('CLOUDY_PIXEL_PERCENTAGE', 20))
        ndvi_collection = collection.map(_ndvi_sentinel)
    else:
        collection = collection.filter(ee.Filter.lte('CLOUD_COVER', 20))
        ndvi_collection = collection.map(_ndvi_landsat8)

    quantidade = int(collection.size().getInfo())
    if quantidade == 0:
        raise RuntimeError(
            f'Nenhuma imagem encontrada para {sensor_nome} no periodo {data_inicio} a {data_fim}.'
        )

    ndvi_mean_image = ndvi_collection.mean()

    stats = ndvi_mean_image.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=ee_geom,
        scale=conf['scale'],
        maxPixels=1e13,
        bestEffort=True
    ).getInfo()

    ndvi_medio = stats.get('ndvi')
    if ndvi_medio is None:
        raise RuntimeError(
            f'Nao foi possivel calcular o NDVI medio para {sensor_nome} no periodo informado.'
        )

    return {
        'ndvi_medio': float(ndvi_medio),
        'quantidade_imagens': quantidade
    }