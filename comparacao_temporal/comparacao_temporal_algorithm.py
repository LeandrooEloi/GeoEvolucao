# -*- coding: utf-8 -*-

"""
/***************************************************************************
 ComparacaoTemporalAlgorithm
                                 A QGIS plugin
 Comparacao temporal de areas com NDVI
                              -------------------
        begin                : 2026-03-30
        copyright            : (C) 2026 by Leandro Eloi
        email                : leandroodev001@gmail.com
 ***************************************************************************/
"""

__author__ = 'Leandro Eloi'
__date__ = '2026-03-30'
__copyright__ = '(C) 2026 by Leandro Eloi'
__revision__ = '$Format:%H$'

from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (
    QgsProcessing,
    QgsFeatureSink,
    QgsProcessingAlgorithm,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterEnum,
    QgsProcessingParameterString,
    QgsProcessingOutputNumber,
    QgsProcessingOutputString,
    QgsProcessingException,
    QgsFields,
    QgsField,
    QgsFeature,
    QgsDistanceArea,
)


class ComparacaoTemporalAlgorithm(QgsProcessingAlgorithm):
    INPUT = 'INPUT'
    SENSOR = 'SENSOR'
    DATA_INICIO_A = 'DATA_INICIO_A'
    DATA_FIM_A = 'DATA_FIM_A'
    DATA_INICIO_B = 'DATA_INICIO_B'
    DATA_FIM_B = 'DATA_FIM_B'
    OUTPUT = 'OUTPUT'
    AREA_HA = 'AREA_HA'
    STATUS = 'STATUS'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return ComparacaoTemporalAlgorithm()

    def name(self):
        return 'comparacao_temporal_ndvi'

    def displayName(self):
        return self.tr('Comparacao Temporal NDVI')

    def group(self):
        return self.tr('Analise Temporal')

    def groupId(self):
        return 'analise_temporal'

    def shortHelpString(self):
        return self.tr(
            'Recebe uma camada poligonal como area de interesse, '
            'parametros de sensor e dois periodos de analise. '
            'Nesta primeira versao, o algoritmo valida a entrada, '
            'calcula a area em hectares e gera uma camada de saida '
            'com os atributos principais para a futura integracao com NDVI/GEE.'
        )

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterFeatureSource(
                self.INPUT,
                self.tr('Camada de entrada (poligonos)'),
                [QgsProcessing.TypeVectorPolygon]
            )
        )

        self.addParameter(
            QgsProcessingParameterEnum(
                self.SENSOR,
                self.tr('Sensor'),
                options=['Sentinel-2', 'Landsat 8'],
                defaultValue=0
            )
        )

        self.addParameter(
            QgsProcessingParameterString(
                self.DATA_INICIO_A,
                self.tr('Data inicial do Periodo A (YYYY-MM-DD)')
            )
        )

        self.addParameter(
            QgsProcessingParameterString(
                self.DATA_FIM_A,
                self.tr('Data final do Periodo A (YYYY-MM-DD)')
            )
        )

        self.addParameter(
            QgsProcessingParameterString(
                self.DATA_INICIO_B,
                self.tr('Data inicial do Periodo B (YYYY-MM-DD)')
            )
        )

        self.addParameter(
            QgsProcessingParameterString(
                self.DATA_FIM_B,
                self.tr('Data final do Periodo B (YYYY-MM-DD)')
            )
        )

        self.addParameter(
            QgsProcessingParameterFeatureSink(
                self.OUTPUT,
                self.tr('Camada de saida')
            )
        )

        self.addOutput(
            QgsProcessingOutputNumber(
                self.AREA_HA,
                self.tr('Area total (ha)')
            )
        )

        self.addOutput(
            QgsProcessingOutputString(
                self.STATUS,
                self.tr('Status')
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        source = self.parameterAsSource(parameters, self.INPUT, context)
        if source is None:
            raise QgsProcessingException(
                self.tr('Nao foi possivel carregar a camada de entrada.')
            )

        sensor_idx = self.parameterAsEnum(parameters, self.SENSOR, context)
        sensores = ['Sentinel-2', 'Landsat 8']
        if sensor_idx < 0 or sensor_idx >= len(sensores):
            raise QgsProcessingException(
                self.tr('Sensor invalido selecionado.')
            )
        sensor_nome = sensores[sensor_idx]

        data_inicio_a = self.parameterAsString(parameters, self.DATA_INICIO_A, context).strip()
        data_fim_a = self.parameterAsString(parameters, self.DATA_FIM_A, context).strip()
        data_inicio_b = self.parameterAsString(parameters, self.DATA_INICIO_B, context).strip()
        data_fim_b = self.parameterAsString(parameters, self.DATA_FIM_B, context).strip()

        if not all([data_inicio_a, data_fim_a, data_inicio_b, data_fim_b]):
            raise QgsProcessingException(
                self.tr('Preencha todas as datas dos periodos A e B.')
            )

        features = list(source.getFeatures())
        if not features:
            raise QgsProcessingException(
                self.tr('A camada de entrada nao possui feicoes.')
            )

        distance_area = QgsDistanceArea()
        distance_area.setSourceCrs(source.sourceCrs(), context.transformContext())
        distance_area.setEllipsoid('WGS84')

        new_fields = QgsFields(source.fields())
        new_fields.append(QgsField('sensor', QVariant.String, len=20))
        new_fields.append(QgsField('periodo_a', QVariant.String, len=40))
        new_fields.append(QgsField('periodo_b', QVariant.String, len=40))
        new_fields.append(QgsField('area_ha', QVariant.Double, len=20, prec=4))

        sink, dest_id = self.parameterAsSink(
            parameters,
            self.OUTPUT,
            context,
            new_fields,
            source.wkbType(),
            source.sourceCrs()
        )

        if sink is None:
            raise QgsProcessingException(
                self.tr('Nao foi possivel criar a camada de saida.')
            )

        total_features = len(features)
        area_total_m2 = 0.0
        processadas = 0

        for current, feature in enumerate(features):
            if feedback.isCanceled():
                break

            geom = feature.geometry()
            if geom is None or geom.isEmpty():
                feedback.pushInfo(
                    self.tr(f'Feicao {current + 1} ignorada: geometria vazia.')
                )
                feedback.setProgress(int(((current + 1) / total_features) * 100))
                continue

            try:
                area_m2 = distance_area.measureArea(geom)
            except Exception as e:
                feedback.pushInfo(
                    self.tr(f'Erro ao calcular area da feicao {current + 1}: {str(e)}')
                )
                feedback.setProgress(int(((current + 1) / total_features) * 100))
                continue

            area_ha = area_m2 / 10000.0
            area_total_m2 += area_m2
            processadas += 1

            new_feature = QgsFeature(new_fields)
            new_feature.setGeometry(geom)
            attrs = feature.attributes() + [
                sensor_nome,
                f'{data_inicio_a} a {data_fim_a}',
                f'{data_inicio_b} a {data_fim_b}',
                round(area_ha, 4)
            ]
            new_feature.setAttributes(attrs)

            sink.addFeature(new_feature, QgsFeatureSink.FastInsert)
            feedback.setProgress(int(((current + 1) / total_features) * 100))

        area_total_ha = area_total_m2 / 10000.0

        if processadas == 0:
            status = 'Nenhuma feicao valida foi processada.'
        else:
            status = (
                'Estrutura base executada com sucesso. '
                'Proxima etapa: integrar o calculo NDVI com Google Earth Engine.'
            )

        feedback.pushInfo(f'Sensor selecionado: {sensor_nome}')
        feedback.pushInfo(f'Periodo A: {data_inicio_a} a {data_fim_a}')
        feedback.pushInfo(f'Periodo B: {data_inicio_b} a {data_fim_b}')
        feedback.pushInfo(f'Feicoes processadas: {processadas}')
        feedback.pushInfo(f'Area total (ha): {round(area_total_ha, 4)}')

        return {
            self.OUTPUT: dest_id,
            self.AREA_HA: round(area_total_ha, 4),
            self.STATUS: status
        }