from typing import Any, Dict, List, Tuple
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, root_validator

app = FastAPI(title="Optimizador de Portafolio", version="1.0.0")

# Habilitar CORS para pruebas locales del frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # en producción, restringe orígenes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Modelos ----------

class Item(BaseModel):
    nombre: str = Field(..., min_length=1)
    peso: int = Field(..., ge=0)
    ganancia: int = Field(..., ge=0)

class RequestModelo(BaseModel):
    capacidad: int = Field(..., ge=0)
    objetos: List[Dict[str, Any]]

    @root_validator(pre=True)
    def normalizar_y_validar(cls, values):
        # Normaliza claves "nombre:", "peso:", "ganancia:" -> sin ":"
        objs = values.get("objetos", [])
        normalizados = []
        for raw in objs:
            # 1) normaliza claves (lower y quita ":" final)
            norm = { (k.rstrip(":").lower() if isinstance(k, str) else k): v for k, v in raw.items() }
            # 2) aceptar "id" como sinónimo de "nombre" (por UI)
            if "nombre" not in norm and "id" in norm:
                norm["nombre"] = norm["id"]

            # 3) convertir a enteros si vienen como strings numéricas
            def to_int(x, campo):
                if isinstance(x, int):
                    return x
                if isinstance(x, str) and x.strip().isdigit():
                    return int(x.strip())
                # permitir "0" y números positivos; rechazar otros formatos
                raise ValueError(f'El campo "{campo}" debe ser un entero >= 0')

            if "nombre" not in norm:
                if "nombre" in raw:
                    # por si clave original tiene mayúsculas
                    norm["nombre"] = raw["nombre"]
                else:
                    raise ValueError('Falta el campo "nombre" (o "id") en un objeto')

            if "peso" not in norm:
                raise ValueError('Falta el campo "peso" en un objeto')
            if "ganancia" not in norm:
                raise ValueError('Falta el campo "ganancia" en un objeto')

            try:
                norm["peso"] = to_int(norm["peso"], "peso")
                norm["ganancia"] = to_int(norm["ganancia"], "ganancia")
            except ValueError as e:
                raise ValueError(str(e))

            # Validar nombre no vacío
            if not isinstance(norm["nombre"], str) or not norm["nombre"].strip():
                raise ValueError('El campo "nombre" debe ser texto no vacío')

            normalizados.append(norm)

        values["objetos"] = normalizados
        return values

class ResponseModelo(BaseModel):
    seleccionados: List[str]
    ganancia_total: int
    peso_total: int

# ---------- Algoritmo (PD, mochila 0/1) ----------

def knapsack(capacidad: int, items: List[Item]) -> Tuple[List[str], int, int]:
    n = len(items)
    # dp[i][w] = ganancia máxima con primeros i items y capacidad w
    dp = [[0]*(capacidad+1) for _ in range(n+1)]
    keep = [[False]*(capacidad+1) for _ in range(n+1)]

    pesos = [it.peso for it in items]
    vals  = [it.ganancia for it in items]

    for i in range(1, n+1):
        wi, vi = pesos[i-1], vals[i-1]
        for w in range(0, capacidad+1):
            # Opción 1: no tomar item i
            dp[i][w] = dp[i-1][w]
            # Opción 2: tomar item i si cabe
            if wi <= w:
                cand = dp[i-1][w-wi] + vi
                if cand > dp[i][w]:
                    dp[i][w] = cand
                    keep[i][w] = True

    # Reconstrucción de la selección
    seleccionados = []
    w = capacidad
    peso_total = 0
    for i in range(n, 0, -1):
        if keep[i][w]:
            seleccionados.append(items[i-1].nombre)
            w -= items[i-1].peso
            peso_total += items[i-1].peso

    seleccionados.reverse()
    ganancia_total = dp[n][capacidad]
    return seleccionados, ganancia_total, peso_total

# ---------- Endpoint ----------

@app.post("/optimizar", response_model=ResponseModelo)
def optimizar(req: RequestModelo):
    try:
        items = [Item(**o) for o in req.objetos]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Error de validación: {str(e)}")

    if not isinstance(req.capacidad, int) or req.capacidad < 0:
        raise HTTPException(status_code=422, detail="capacidad debe ser un entero >= 0")

    seleccionados, ganancia_total, peso_total = knapsack(req.capacidad, items)

    return ResponseModelo(
        seleccionados=seleccionados,
        ganancia_total=ganancia_total,
        peso_total=peso_total
    )
