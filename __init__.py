# -*- coding: utf-8 -*-

def classFactory(iface):
    from .comparacao_temporal import ComparacaoTemporalPlugin
    return ComparacaoTemporalPlugin(iface)