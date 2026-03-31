# -*- coding: utf-8 -*-

"""
/***************************************************************************
 ComparacaoTemporalPlugin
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

from qgis.core import QgsApplication
from .comparacao_temporal_provider import ComparacaoTemporalProvider


class ComparacaoTemporalPlugin:

    def __init__(self):
        self.provider = None

    def initProcessing(self):
        self.provider = ComparacaoTemporalProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):
        self.initProcessing()

    def unload(self):
        if self.provider:
            QgsApplication.processingRegistry().removeProvider(self.provider)