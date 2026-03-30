import ee

PROJECT_ID = "analise-plantacao-gee"

def autenticar_ee():
    try:
        ee.Initialize(project=PROJECT_ID)
    except Exception:
        ee.Authenticate(auth_mode="localhost")
        ee.Initialize(project=PROJECT_ID)