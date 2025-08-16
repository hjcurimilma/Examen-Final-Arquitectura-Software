import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def post(payload):
    return client.post("/optimizar", json=payload)

def test_exito_caso1():
    data = {
        "capacidad": 10000,
        "objetos": [
            {"nombre": "Fondo_A", "peso": 2000, "ganancia": 1500},
            {"nombre": "Fondo_B", "peso": 4000, "ganancia": 3500},
            {"nombre": "Fondo_C", "peso": 5000, "ganancia": 4000},
            {"nombre": "Fondo_D", "peso": 3000, "ganancia": 2500},
            {"nombre": "Fondo_E", "peso": 1500, "ganancia": 1800}
        ]
    }
    r = post(data)
    assert r.status_code == 200
    res = r.json()
    assert set(res["seleccionados"]) == set(["Fondo_B", "Fondo_C", "Fondo_E"])
    assert res["ganancia_total"] == 9300
    assert res["peso_total"] == 10000

def test_exito_caso2():
    data = {
        "capacidad": 8000,
        "objetos": [
            {"nombre:": "Acción_X", "peso": 1000, "ganancia": 800},
            {"nombre:": "Acción_Y", "peso": 2500, "ganancia": 2200},
            {"nombre:": "Acción_Z", "peso": 3000, "ganancia": 2800},
            {"nombre:": "Bono_P", "peso": 4000, "ganancia": 3000},
            {"nombre:": "Bono_Q", "peso": 1500, "ganancia": 1200}
        ]
    }
    r = post(data)
    assert r.status_code == 200
    res = r.json()
    assert set(res["seleccionados"]) == set(["Acción_Y", "Acción_Z", "Bono_Q"])
    assert res["ganancia_total"] == 6200
    assert res["peso_total"] == 7000

def test_exito_caso3():
    data = {
        "capacidad": 5000,
        "objetos": [
            {"nombre:": "Cripto_1", "peso": 500, "ganancia": 700},
            {"nombre:": "Cripto_2", "peso": 800, "ganancia": 1000},
            {"nombre:": "ETF_1",   "peso": 1500, "ganancia": 1300},
            {"nombre:": "ETF_2",   "peso": 2000, "ganancia": 1800},
            {"nombre:": "NFT_Alpha","peso":3000, "ganancia": 2500}
        ]
    }
    r = post(data)
    assert r.status_code == 200
    res = r.json()
    assert set(res["seleccionados"]) == set(["Cripto_1","Cripto_2","ETF_2","ETF_1"])
    assert res["ganancia_total"] == 4800
    assert res["peso_total"] == 5000

def test_capacidad_cero():
    data = {"capacidad": 0, "objetos": [{"nombre":"A","peso":1,"ganancia":10}]}
    r = post(data)
    assert r.status_code == 200
    assert r.json()["ganancia_total"] == 0
    assert r.json()["peso_total"] == 0
    assert r.json()["seleccionados"] == []

def test_validacion_negativos():
    data = {"capacidad": -1, "objetos": []}
    r = post(data)
    assert r.status_code == 422

def test_validacion_tipos():
    data = {"capacidad": 1000, "objetos": [{"nombre":"A","peso":"x","ganancia":10}]}
    r = post(data)
    assert r.status_code == 422

def test_peso_cero_ganancia_positiva():  # caso límite
    data = {"capacidad": 10, "objetos": [{"nombre":"Free","peso":0,"ganancia":5}]}
    r = post(data)
    assert r.status_code == 200
    assert r.json()["ganancia_total"] == 5
    assert r.json()["seleccionados"] == ["Free"]

def test_duplicados():
    data = {"capacidad": 5, "objetos": [
        {"nombre":"X","peso":2,"ganancia":3},
        {"nombre":"X","peso":3,"ganancia":4}
    ]}
    r = post(data)
    assert r.status_code == 200
    # cualquiera de las dos combinaciones óptimas es válida (2+3=5)
    assert r.json()["ganancia_total"] in (7,)
