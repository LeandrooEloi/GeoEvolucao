# -*- coding: utf-8 -*-

"""
/***************************************************************************
 ComparacaoTemporalProvider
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

from qgis.PyQt.QtGui import QIcon
from qgis.core import QgsProcessingProvider
from .comparacao_temporal_algorithm import ComparacaoTemporalAlgorithm


class ComparacaoTemporalProvider(QgsProcessingProvider):

    def loadAlgorithms(self):
        self.addAlgorithm(ComparacaoTemporalAlgorithm())

    def id(self):
        return 'comparacao_temporal'

    def name(self):
        return self.tr('NDVI Temporal')

    def longName(self):
        return self.tr('NDVI Temporal - Analise Temporal')

    def icon(self):
        return QIcon()

    def unload(self):
        pass