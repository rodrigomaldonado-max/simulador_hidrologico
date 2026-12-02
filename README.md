# Simulador Hidrológico y Gestión de Riego (NiceGUI + SQLModel)

Aplicación web reactiva en Python para simular eventos de lluvia, estimar caudales pico mediante el Método Racional modificado, evaluar riesgos de desborde en quebradas/canales y gestionar derivaciones para riego agrícola.

## Requisitos
- Python 3.10 o superior

## Instalación y Ejecución
```bash
python -m venv .venv
# En Windows: .venv\Scripts\activate
# En Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Abrir en el navegador: `http://localhost:8080`


## Ejecución con Docker

Requisitos: Docker y Docker Compose instalados.

### Opción 1: Docker Compose (recomendada)
```bash
docker compose up --build
```
Abrir en el navegador: `http://localhost:8080`

Para detener: `docker compose down`
(la base de datos se conserva en el volumen `datos_hidrologia`).

### Opción 2: Docker sin Compose
```bash
docker build -t simulador-hidrologico .
docker run -d --name simulador_hidrologico -p 8080:8080 -v datos_hidrologia:/data simulador-hidrologico
```
