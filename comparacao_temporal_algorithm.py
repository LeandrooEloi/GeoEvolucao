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

from datetime import datetime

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
)

from .core.ee_auth import initialize_ee_from_settings
from .core.geometry_utils import calcular_area_ha, qgs_geometry_to_ee_geometry
from .core.ndvi_service import calcular_ndvi_medio_periodo


class ComparacaoTemporalAlgorithm(QgsProcessingAlgorithm):
    INPUT = 'INPUT'
    SENSOR = 'SENSOR'
    DATA_INICIO_A = 'DATA_INICIO_A'
    DATA_FIM_A = 'DATA_FIM_A'
    DATA_INICIO_B = 'DATA_INICIO_B'
    DATA_FIM_B = 'DATA_FIM_B'
    OUTPUT = 'OUTPUT'
    AREA_HA = 'AREA_HA'
    NDVI_A = 'NDVI_A'
    NDVI_B = 'NDVI_B'
    DELTA_NDVI = 'DELTA_NDVI'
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
            'Calcula NDVI medio para dois periodos sobre uma area poligonal '
            'usando Google Earth Engine e retorna a diferenca entre os periodos.'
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
            QgsProcessingOutputNumber(
                self.NDVI_A,
                self.tr('NDVI medio A')
            )
        )

        self.addOutput(
            QgsProcessingOutputNumber(
                self.NDVI_B,
                self.tr('NDVI medio B')
            )
        )

        self.addOutput(
            QgsProcessingOutputNumber(
                self.DELTA_NDVI,
                self.tr('Delta NDVI')
            )
        )

        self.addOutput(
            QgsProcessingOutputString(
                self.STATUS,
                self.tr('Status')
            )
        )

    def _validar_data(self, date_str, label):
        try:
            return datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            raise QgsProcessingException(
                self.tr(f'{label} deve estar no formato YYYY-MM-DD.')
            )

    def _validar_resultado_ndvi(self, resultado, periodo_label):
        if not isinstance(resultado, dict):
            raise QgsProcessingException(
                self.tr(f'Retorno invalido do NDVI para {periodo_label}.')
            )

        if 'ndvi_medio' not in resultado or 'quantidade_imagens' not in resultado:
            raise QgsProcessingException(
                self.tr(f'Retorno incompleto do NDVI para {periodo_label}.')
            )

        ndvi_medio = resultado['ndvi_medio']
        quantidade_imagens = resultado['quantidade_imagens']

        if quantidade_imagens is None or int(quantidade_imagens) <= 0:
            raise QgsProcessingException(
                self.tr(f'Nenhuma imagem valida encontrada para {periodo_label}.')
            )

        if ndvi_medio is None:
            raise QgsProcessingException(
                self.tr(f'Nao foi possivel calcular o NDVI medio para {periodo_label}.')
            )

        return float(ndvi_medio), int(quantidade_imagens)

    def processAlgorithm(self, parameters, context, feedback):
        try:
            initialize_ee_from_settings(test_connection=True)
        except Exception as e:
            raise QgsProcessingException(str(e))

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

        dt_inicio_a = self._validar_data(data_inicio_a, 'Data inicial do Periodo A')
        dt_fim_a = self._validar_data(data_fim_a, 'Data final do Periodo A')
        dt_inicio_b = self._validar_data(data_inicio_b, 'Data inicial do Periodo B')
        dt_fim_b = self._validar_data(data_fim_b, 'Data final do Periodo B')

        if dt_inicio_a > dt_fim_a:
            raise QgsProcessingException(
                self.tr('No Periodo A, a data inicial nao pode ser maior que a data final.')
            )

        if dt_inicio_b > dt_fim_b:
            raise QgsProcessingException(
                self.tr('No Periodo B, a data inicial nao pode ser maior que a data final.')
            )

        features = list(source.getFeatures())
        if not features:
            raise QgsProcessingException(
                self.tr('A camada de entrada nao possui feicoes.')
            )

        new_fields = QgsFields(source.fields())
        new_fields.append(QgsField('sensor', QVariant.String, len=20))
        new_fields.append(QgsField('periodo_a', QVariant.String, len=40))
        new_fields.append(QgsField('periodo_b', QVariant.String, len=40))
        new_fields.append(QgsField('area_ha', QVariant.Double, len=20, prec=4))
        new_fields.append(QgsField('ndvi_a', QVariant.Double, len=20, prec=6))
        new_fields.append(QgsField('ndvi_b', QVariant.Double, len=20, prec=6))
        new_fields.append(QgsField('delta_ndvi', QVariant.Double, len=20, prec=6))
        new_fields.append(QgsField('imgs_a', QVariant.Int))
        new_fields.append(QgsField('imgs_b', QVariant.Int))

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
        processadas = 0
        area_total_ha = 0.0
        ndvi_a_vals = []
        ndvi_b_vals = []
        delta_vals = []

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
                area_ha = calcular_area_ha(
                    geom,
                    source.sourceCrs(),
                    context.transformContext()
                )

                ee_geom = qgs_geometry_to_ee_geometry(
                    geom,
                    source.sourceCrs(),
                    context.transformContext()
                )

                resultado_a = calcular_ndvi_medio_periodo(
                    sensor_nome, data_inicio_a, data_fim_a, ee_geom
                )
                resultado_b = calcular_ndvi_medio_periodo(
                    sensor_nome, data_inicio_b, data_fim_b, ee_geom
                )

                ndvi_a, imgs_a = self._validar_resultado_ndvi(resultado_a, 'Periodo A')
                ndvi_b, imgs_b = self._validar_resultado_ndvi(resultado_b, 'Periodo B')
                delta_ndvi = ndvi_b - ndvi_a

            except Exception as e:
                feedback.pushInfo(
                    self.tr(f'Erro ao processar a feicao {current + 1}: {str(e)}')
                )
                feedback.setProgress(int(((current + 1) / total_features) * 100))
                continue

            processadas += 1
            area_total_ha += area_ha
            ndvi_a_vals.append(ndvi_a)
            ndvi_b_vals.append(ndvi_b)
            delta_vals.append(delta_ndvi)

            new_feature = QgsFeature(new_fields)
            new_feature.setGeometry(geom)
            attrs = feature.attributes() + [
                sensor_nome,
                f'{data_inicio_a} a {data_fim_a}',
                f'{data_inicio_b} a {data_fim_b}',
                round(area_ha, 4),
                round(ndvi_a, 6),
                round(ndvi_b, 6),
                round(delta_ndvi, 6),
                int(imgs_a),
                int(imgs_b)
            ]
            new_feature.setAttributes(attrs)
            sink.addFeature(new_feature, QgsFeatureSink.FastInsert)

            feedback.pushInfo(
                self.tr(
                    f'Feicao {current + 1}: area_ha={round(area_ha, 4)}, '
                    f'ndvi_a={round(ndvi_a, 6)}, ndvi_b={round(ndvi_b, 6)}, '
                    f'delta={round(delta_ndvi, 6)}, imgs_a={imgs_a}, imgs_b={imgs_b}'
                )
            )

            feedback.setProgress(int(((current + 1) / total_features) * 100))

        if processadas == 0:
            status = 'Nenhuma feicao valida foi processada.'
            ndvi_a_medio = 0.0
            ndvi_b_medio = 0.0
            delta_medio = 0.0
        else:
            ndvi_a_medio = sum(ndvi_a_vals) / len(ndvi_a_vals)
            ndvi_b_medio = sum(ndvi_b_vals) / len(ndvi_b_vals)
            delta_medio = sum(delta_vals) / len(delta_vals)
            status = 'Comparacao temporal NDVI executada com sucesso.'

        feedback.pushInfo(f'Sensor selecionado: {sensor_nome}')
        feedback.pushInfo(f'Periodo A: {data_inicio_a} a {data_fim_a}')
        feedback.pushInfo(f'Periodo B: {data_inicio_b} a {data_fim_b}')
        feedback.pushInfo(f'Feicoes processadas: {processadas}')
        feedback.pushInfo(f'Area total (ha): {round(area_total_ha, 4)}')
        feedback.pushInfo(f'NDVI medio A: {round(ndvi_a_medio, 6)}')
        feedback.pushInfo(f'NDVI medio B: {round(ndvi_b_medio, 6)}')
        feedback.pushInfo(f'Delta NDVI medio: {round(delta_medio, 6)}')

        return {
            self.OUTPUT: dest_id,
            self.AREA_HA: round(area_total_ha, 4),
            self.NDVI_A: round(ndvi_a_medio, 6),
            self.NDVI_B: round(ndvi_b_medio, 6),
            self.DELTA_NDVI: round(delta_medio, 6),
            self.STATUS: status
        }