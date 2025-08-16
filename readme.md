# Optimizador de Portafolio (Mochila 0/1)

Proyecto completo (backend + frontend + pruebas + Docker) para optimizar la selección de proyectos/activos bajo un presupuesto usando **Programación Dinámica** (problema de **Mochila 0/1**). Incluye un microservicio `POST /optimizar`, una interfaz web para cargar datos y visualizar resultados, casos de prueba automatizados y guía de despliegue.

---

## Tabla de contenidos

* [Arquitectura](#arquitectura)
* [Tecnologías](#tecnologías)
* [Estructura del repositorio](#estructura-del-repositorio)
* [API: Especificación](#api-especificación)
* [Algoritmo: Mochila 01](#algoritmo-mochila-01)
* [Puesta en marcha (local)](#puesta-en-marcha-local)
* [Pruebas automatizadas](#pruebas-automatizadas)
* [Despliegue con Docker (Ubuntu Server)](#despliegue-con-docker-ubuntu-server)
* [Despliegue con Docker Compose (opcional)](#despliegue-con-docker-compose-opcional)
* [Configuración del Frontend](#configuración-del-frontend)
* [Ejemplos de uso (curl)](#ejemplos-de-uso-curl)
* [Solución de problemas](#solución-de-problemas)
* [Notas de seguridad y rendimiento](#notas-de-seguridad-y-rendimiento)
* [Licencia](#licencia)

---

## Arquitectura

```
+---------------------+         HTTP (JSON)         +-----------------------+
|  Frontend (Nginx)   |  ------------------------->  |  Backend (FastAPI)    |
|  HTML/CSS/JS        |                              |  /optimizar (POST)    |
|  Tabla + Gráfico    |  <-------------------------  |  Swagger /docs        |
+---------------------+         Respuesta JSON      +-----------------------+
         |                                                     |
         |                         Docker                      |
         +------------------- Docker network ------------------+
```

* **Frontend**: formulario para capacidad y lista dinámica de proyectos; muestra resultados y un gráfico de barras.
* **Backend**: microservicio FastAPI con validaciones, algoritmo de PD y documentación OpenAPI/Swagger.
* **Pruebas**: `pytest` cubre casos de éxito, errores y bordes (capacidad 0, peso 0, tipos inválidos).
* **Contenedores**: imágenes separadas para backend y frontend; red Docker común.

---

## Tecnologías

* **Backend**: Python 3.11, FastAPI, Uvicorn, Pydantic.
* **Frontend**: HTML, CSS, JavaScript (Vanilla) + Chart.js (CDN).
* **Pruebas**: Pytest (FastAPI TestClient).
* **Infra**: Docker / Docker Compose.

---

## Estructura del repositorio

```
.
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── test_main.py
│   └── Dockerfile
├── frontend/
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── Dockerfile
└── README.md  (este archivo)
```

> **OpenAPI/Swagger**: disponible automáticamente en `http://<host>:8000/docs` (y `/openapi.json`).

---

## API: Especificación

* **Endpoint**: `POST /optimizar`
* **Content-Type**: `application/json`

### Request (JSON)

```json
{
  "capacidad": 10000,
  "objetos": [
    { "nombre": "Fondo_A", "peso": 2000, "ganancia": 1500 },
    { "nombre": "Fondo_B", "peso": 4000, "ganancia": 3500 }
  ]
}
```

**Reglas y validaciones:**

* `capacidad`: entero ≥ 0 (presupuesto).
* Cada objeto debe tener:

  * `nombre`: texto no vacío.
  * `peso`: entero ≥ 0 (costo).
  * `ganancia`: entero ≥ 0 (beneficio esperado).
* Se devuelve **422** si los datos son inválidos (con `detail` explicando el error).

> **Robustez**: si llegan claves “irregulares” como `"nombre:"` (con `:` final), el backend las normaliza para aceptar esos datos.

### Response (JSON)

```json
{
  "seleccionados": ["Fondo_B", "Fondo_C", "Fondo_E"],
  "ganancia_total": 9300,
  "peso_total": 10000
}
```

* `seleccionados`: nombres de proyectos elegidos.
* `ganancia_total`: suma de las ganancias elegidas.
* `peso_total`: suma de los pesos elegidos (≤ capacidad).

---

## Algoritmo: Mochila 01

* **Tipo**: Programación Dinámica (PD), iterativa.
* **Idea**:

  * `dp[i][w]` = mejor ganancia usando los primeros `i` proyectos con presupuesto `w`.
  * Se compara **no tomar** el proyecto `i` vs **tomarlo** (si cabe).
  * Se usa una matriz `keep[i][w]` para reconstruir los ítems seleccionados al final.
* **Complejidad**: `O(n * capacidad)` en tiempo y `O(n * capacidad)` en memoria.
* **Reconstrucción**: recorrido inverso sobre `keep` para armar `seleccionados`.

---

## Puesta en marcha (local)

### Requisitos

* Python 3.11+
* Navegador moderno

### Backend

```bash
cd backend
python -m venv .venv
# Linux/Mac
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Visita Swagger: `http://localhost:8000/docs`.

### Frontend

Abrir `frontend/index.html` directamente en el navegador:

```bash
# Opción simple con Python (puerto 8080)
cd frontend
python3 -m http.server 8080
# Navega a: http://localhost:8080
```

> Si el backend corre en otra IP/puerto, **ajusta** `API_URL` dentro de `frontend/app.js`.

---

## Pruebas automatizadas

```bash
cd backend
pytest -q
```

Incluye:

* Casos de éxito (3 datasets diferentes).
* Capacidad 0.
* Tipos inválidos / negativos.
* Ítems duplicados / peso 0.

---

## Despliegue con Docker (Ubuntu Server)

> Supone Docker y el plugin de compose ya instalados. Si no:
>
> ```bash
> sudo apt-get update
> sudo apt-get install -y docker.io docker-compose-plugin
> sudo systemctl enable docker && sudo systemctl start docker
> sudo usermod -aG docker $USER && newgrp docker
> docker run --rm hello-world
> ```

### 1) Backend

```bash
# Construir
cd backend
docker build -t optimizador-backend:1.0 .

# (opcional) Red para agrupar servicios
docker network create optimizador-net

# Ejecutar
docker run -d --name optimizador-back \
  --restart unless-stopped \
  --network optimizador-net \
  -p 8000:8000 \
  optimizador-backend:1.0
```

Probar:

```bash
curl -X POST http://localhost:8000/optimizar \
  -H "Content-Type: application/json" \
  -d '{"capacidad":1000,"objetos":[{"nombre":"A","peso":500,"ganancia":800}]}'
```

Logs:

```bash
docker logs -f optimizador-back
```

### 2) Frontend (Nginx estático)

Asegúrate de **configurar** `API_URL` en `frontend/app.js` con la IP del servidor (si se accede desde otro equipo).

```bash
cd ../frontend
docker build -t optimizador-frontend:1.0 .

docker run -d --name optimizador-front \
  --restart unless-stopped \
  --network optimizador-net \
  -p 8080:80 \
  optimizador-frontend:1.0
```

Abrir en el navegador: `http://localhost:8080/`.


---

## Despliegue con Docker Compose (opcional)

Crear `compose.yaml` en la raíz:

```yaml
services:
  backend:
    build: ./backend
    image: optimizador-backend:1.0
    container_name: optimizador-back
    ports:
      - "8000:8000"
    restart: unless-stopped

  frontend:
    build: ./frontend
    image: optimizador-frontend:1.0
    container_name: optimizador-front
    ports:
      - "8080:80"
    restart: unless-stopped

networks:
  default:
    name: optimizador-net
```

Levantar/Ver/Detener:

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f
docker compose down
```

---

## Configuración del Frontend

En `frontend/app.js`, ajusta la URL del backend:

```js
// Ejemplo si backend está expuesto en la misma máquina:
const API_URL = "http://localhost:8000/optimizar";

// Ejemplo si accedes desde otra PC/tu Windows al Ubuntu Server:
const API_URL = "http://<IP-de-ubuntu>:8000/optimizar";
```

El frontend permite:

* Agregar/eliminar filas de proyectos.
* Ingresar capacidad.
* Botones **Calcular** y **Limpiar**.
* Visualización de resultados y gráfico de barras (Chart.js).

---

## Ejemplos de uso (curl)

### Ejemplo 1

```bash
curl -X POST http://localhost:8000/optimizar \
  -H "Content-Type: application/json" \
  -d '{
    "capacidad": 10000,
    "objetos": [
      {"nombre": "Fondo_A", "peso": 2000, "ganancia": 1500},
      {"nombre": "Fondo_B", "peso": 4000, "ganancia": 3500},
      {"nombre": "Fondo_C", "peso": 5000, "ganancia": 4000},
      {"nombre": "Fondo_D", "peso": 3000, "ganancia": 2500},
      {"nombre": "Fondo_E", "peso": 1500, "ganancia": 1800}
    ]
  }'
```

Respuesta esperada (puede variar el orden de `seleccionados`):

```json
{
  "seleccionados": ["Fondo_B", "Fondo_C", "Fondo_E"],
  "ganancia_total": 9300,
  "peso_total": 10000
}
```

### Ejemplo 2

```bash
curl -X POST http://localhost:8000/optimizar \
  -H "Content-Type: application/json" \
  -d '{
    "capacidad": 8000,
    "objetos": [
      {"nombre":"Accion_X","peso":1000,"ganancia":800},
      {"nombre":"Accion_Y","peso":2500,"ganancia":2200},
      {"nombre":"Accion_Z","peso":3000,"ganancia":2800},
      {"nombre":"Bono_P","peso":4000,"ganancia":3000},
      {"nombre":"Bono_Q","peso":1500,"ganancia":1200}
    ]
  }'
```

Respuesta esperada:

```json
{
  "seleccionados": ["Accion_Y", "Accion_Z", "Bono_Q"],
  "ganancia_total": 6200,
  "peso_total": 7000
}
```

---

## Solución de problemas

* **No accedo desde mi PC al Ubuntu (VirtualBox)**
  Usa **Bridged Adapter** o configura **Port Forwarding** para puertos 8000/8080.

* **CORS al llamar desde el navegador**
  El backend viene con CORS abierto (`allow_origins=["*"]`). En producción, restringe a los dominios esperados.

* **“permission denied” con Docker**
  Agrega tu usuario al grupo docker y reinicia sesión:

  ```bash
  sudo usermod -aG docker $USER
  newgrp docker
  ```

* **Puerto en uso**
  Cambia `-p` o libera el puerto:

  ```bash
  sudo lsof -i :8000
  sudo kill -9 <PID>
  ```

* **Cambios en archivos no se ven**
  Si corres con imágenes ya construidas, reconstruye (`docker build …`) o usa montajes `-v` en modo desarrollo.

---

## Notas de seguridad y rendimiento

* **Validación de entrada**: el backend valida tipos y rangos; mantiene mensajes de error claros.
* **CORS**: en producción, configura orígenes permitidos de forma explícita.
* **Rendimiento**: PD es `O(n * capacidad)`. Si `capacidad` es muy grande:

  * Escala unidades.
* **Robustez**: el backend acepta claves como `"nombre:"` → se normalizan a `"nombre"`.

---

## Licencia

MIT — úsalo, modifícalo y compártelo libremente con atribución.

