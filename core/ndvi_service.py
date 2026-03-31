import ee

def _colecao_por_sensor(sensor):
    if sensor == "Sentinel-2":
        return ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED"), "B8", "B4"
    elif sensor == "Landsat 8":
        return ee.ImageCollection("LANDSAT/LC08/C02/T1_L2"), "SR_B5", "SR_B4"
    else:
        raise ValueError(f"Sensor não suportado: {sensor}")


def _aplicar_mascara_basica(img, sensor):
    if sensor == "Sentinel-2":
        return img.divide(10000)
    elif sensor == "Landsat 8":
        return img.multiply(0.0000275).add(-0.2)
    return img


def _calcular_ndvi_medio(colecao, geom, banda_nir, banda_red, sensor):
    imagem = colecao.map(lambda img: _aplicar_mascara_basica(img, sensor)) \
                    .median() \
                    .clip(geom)

    ndvi = imagem.normalizedDifference([banda_nir, banda_red]).rename("NDVI")

    stats = ndvi.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=geom,
        scale=30,
        maxPixels=1e13
    )

    return ndvi, stats.get("NDVI")


def comparar_periodos(perimetro, a_ini, a_fim, b_ini, b_fim, sensor):
    colecao_base, banda_nir, banda_red = _colecao_por_sensor(sensor)

    colecao_a = colecao_base.filterBounds(perimetro).filterDate(a_ini, a_fim)
    colecao_b = colecao_base.filterBounds(perimetro).filterDate(b_ini, b_fim)

    ndvi_img_a, ndvi_a = _calcular_ndvi_medio(
        colecao_a, perimetro, banda_nir, banda_red, sensor
    )
    ndvi_img_b, ndvi_b = _calcular_ndvi_medio(
        colecao_b, perimetro, banda_nir, banda_red, sensor
    )

    diff_img = ndvi_img_b.subtract(ndvi_img_a).rename("NDVI_DIFF")

    diff_stats = diff_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=perimetro,
        scale=30,
        maxPixels=1e13
    ).get("NDVI_DIFF")

    area_ha = perimetro.area().divide(10000)

    delta_ndvi = ee.Number(ndvi_b).subtract(ee.Number(ndvi_a))

    return {
        "sensor": sensor,
        "area_ha": area_ha.getInfo(),
        "ndvi_medio_a": ee.Number(ndvi_a).getInfo(),
        "ndvi_medio_b": ee.Number(ndvi_b).getInfo(),
        "delta_ndvi": delta_ndvi.getInfo(),
        "ndvi_diff_medio": ee.Number(diff_stats).getInfo(),
        "ndvi_img_a": ndvi_img_a,
        "ndvi_img_b": ndvi_img_b,
        "ndvi_diff_img": diff_img,
    }