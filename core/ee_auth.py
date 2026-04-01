# -*- coding: utf-8 -*-

from qgis.PyQt.QtCore import QSettings
from qgis.PyQt.QtWidgets import QMessageBox, QInputDialog, QLineEdit

try:
    import ee
except ImportError:
    ee = None


SETTINGS_PROJECT_KEY = 'comparacao_temporal/ee_project_id'


def _require_ee():
    if ee is None:
        raise RuntimeError(
            'A biblioteca earthengine-api nao esta instalada no Python do QGIS.'
        )


def get_project_id():
    settings = QSettings()
    return (settings.value(SETTINGS_PROJECT_KEY, '', type=str) or '').strip()


def set_project_id(project_id):
    settings = QSettings()
    settings.setValue(SETTINGS_PROJECT_KEY, project_id.strip())


def clear_project_id():
    settings = QSettings()
    settings.remove(SETTINGS_PROJECT_KEY)


def is_project_id_configurado():
    return bool(get_project_id())


def initialize_ee_from_project_id(project_id, test_connection=False):
    _require_ee()

    if not project_id or not project_id.strip():
        raise RuntimeError('Project ID vazio.')

    ee.Initialize(project=project_id.strip())

    if test_connection:
        valor = ee.Number(1).getInfo()
        if valor != 1:
            raise RuntimeError('Falha ao validar a conexao com o Google Earth Engine.')

    return project_id.strip()


def initialize_ee_from_settings(test_connection=False):
    project_id = get_project_id()

    if not project_id:
        raise RuntimeError(
            'Google Earth Engine nao configurado.\n\n'
            'Acesse: Plugins > NDVI Temporal > Configurar Earth Engine '
            'e informe o project_id antes de executar o algoritmo.'
        )

    try:
        return initialize_ee_from_project_id(project_id, test_connection=test_connection)
    except Exception as e:
        raise RuntimeError(
            'Nao foi possivel inicializar o Google Earth Engine com o project_id salvo.\n\n'
            f'Project ID: {project_id}\n'
            f'Detalhes: {str(e)}'
        )


def configurar_project_id(parent=None):
    atual = get_project_id()

    while True:
        texto, ok = QInputDialog.getText(
            parent,
            'Configurar Google Earth Engine',
            (
                'Informe o Google Cloud project_id do Earth Engine.\n\n'
                'Exemplo:\n'
                'meu-projeto-gee'
            ),
            QLineEdit.Normal,
            atual
        )

        if not ok:
            return False

        project_id = texto.strip()

        if not project_id:
            QMessageBox.warning(
                parent,
                'Project ID obrigatorio',
                'Voce precisa informar um project_id valido.'
            )
            continue

        set_project_id(project_id)

        try:
            initialize_ee_from_project_id(project_id, test_connection=True)
            QMessageBox.information(
                parent,
                'Configuracao salva',
                (
                    'Project ID salvo e validado com sucesso.\n\n'
                    f'Project ID: {project_id}'
                )
            )
        except Exception as e:
            QMessageBox.warning(
                parent,
                'Configuracao salva com aviso',
                (
                    'O project_id foi salvo, mas nao foi possivel validar o Earth Engine agora.\n\n'
                    f'Project ID: {project_id}\n\n'
                    f'Detalhes: {str(e)}\n\n'
                    'Se necessario, ajuste o ambiente Python do QGIS e tente novamente.'
                )
            )

        return True