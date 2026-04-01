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

from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtGui import QAction
from qgis.PyQt.QtWidgets import QMessageBox
from qgis.core import QgsApplication

from .comparacao_temporal_provider import ComparacaoTemporalProvider
from .core.ee_auth import (
    configurar_project_id,
    get_project_id,
    clear_project_id,
)


class ComparacaoTemporalPlugin:

    def __init__(self, iface):
        self.iface = iface
        self.provider = None
        self.actions = []
        self.menu = self.tr('NDVI Temporal')

    def tr(self, text):
        return QCoreApplication.translate('ComparacaoTemporalPlugin', text)

    def initProcessing(self):
        self.provider = ComparacaoTemporalProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def add_action(self, text, callback):
        action = QAction(text, self.iface.mainWindow())
        action.triggered.connect(callback)
        self.iface.addPluginToMenu(self.menu, action)
        self.actions.append(action)
        return action

    def initGui(self):
        self.initProcessing()

        self.add_action(
            self.tr('Configurar Earth Engine'),
            self.abrir_configuracao_ee
        )

        self.add_action(
            self.tr('Mostrar project_id atual'),
            self.mostrar_project_id
        )

        self.add_action(
            self.tr('Limpar configuracao Earth Engine'),
            self.limpar_configuracao_ee
        )

    def abrir_configuracao_ee(self):
        configurar_project_id(parent=self.iface.mainWindow())

    def mostrar_project_id(self):
        project_id = get_project_id()
        if project_id:
            QMessageBox.information(
                self.iface.mainWindow(),
                self.tr('Project ID configurado'),
                self.tr(f'Project ID atual:\n\n{project_id}')
            )
        else:
            QMessageBox.warning(
                self.iface.mainWindow(),
                self.tr('Nao configurado'),
                self.tr(
                    'Nenhum project_id foi configurado ainda.\n\n'
                    'Acesse: Plugins > NDVI Temporal > Configurar Earth Engine'
                )
            )

    def limpar_configuracao_ee(self):
        resposta = QMessageBox.question(
            self.iface.mainWindow(),
            self.tr('Limpar configuracao'),
            self.tr(
                'Deseja remover o project_id salvo do Google Earth Engine?'
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if resposta == QMessageBox.Yes:
            clear_project_id()
            QMessageBox.information(
                self.iface.mainWindow(),
                self.tr('Configuracao removida'),
                self.tr('O project_id salvo foi removido com sucesso.')
            )

    def unload(self):
        for action in self.actions:
            self.iface.removePluginMenu(self.menu, action)
        self.actions.clear()

        if self.provider:
            QgsApplication.processingRegistry().removeProvider(self.provider)
            self.provider = None