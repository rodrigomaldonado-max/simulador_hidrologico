def calcular_hidrograma(
    area_km2: float,
    coef_base: float,
    capacidad_canal_m3s: float,
    tiempo_conc_min: int,
    lluvia_mm_h: float,
    saturacion_pct: float,
    compuerta_riego_pct: float,
) -> dict:
    # 1. Ajuste del coeficiente de escorrentía por humedad previa del suelo
    coef_efectivo = min(0.95, coef_base + (saturacion_pct / 100.0) * 0.25)

    # 2. Fórmula Racional: Q (m³/s) = (C * I * A) / 3.6
    caudal_pico = round((coef_efectivo * lluvia_mm_h * area_km2) / 3.6, 2)

    # 3. Derivación hacia canales de riego (hasta 30% de la capacidad segura)
    derivacion_riego = round((capacidad_canal_m3s * 0.30) * (compuerta_riego_pct / 100.0), 2)
    caudal_neto = round(max(0.0, caudal_pico - derivacion_riego), 2)

    # 4. Clasificación de riesgo según capacidad del cauce
    ratio = caudal_neto / capacidad_canal_m3s
    if ratio < 0.70:
        riesgo = "NORMAL"
        obs = "Caudal dentro de márgenes seguros. Riego operando sin restricción."
    elif ratio <= 1.0:
        riesgo = "PRECAUCION"
        obs = "Cauce al 70-100% de capacidad. Monitorear arrastre de sedimentos."
    else:
        exceso = round(caudal_neto - capacidad_canal_m3s, 2)
        riesgo = "DESBORDE"
        obs = f"ALERTA: Exceso de {exceso} m³/s sobre capacidad del canal. Riesgo en zonas bajas."

    # 5. Serie temporal sintética (hidrograma triangular de 0 a 180 min)
    tiempos = list(range(0, 195, 15))
    t_pico = max(15, tiempo_conc_min)
    t_base = t_pico * 2.5
    serie_caudal = []

    for t in tiempos:
        if t <= t_pico:
            q = caudal_neto * (t / t_pico)
        elif t <= t_base:
            q = caudal_neto * (1 - (t - t_pico) / (t_base - t_pico))
        else:
            q = 0.0
        serie_caudal.append(round(max(0.0, q), 2))

    return {
        "coef_efectivo": round(coef_efectivo, 3),
        "caudal_pico": caudal_pico,
        "caudal_neto": caudal_neto,
        "derivacion_riego": derivacion_riego,
        "riesgo": riesgo,
        "observacion": obs,
        "tiempos": [f"{t}m" for t in tiempos],
        "serie_caudal": serie_caudal,
        "linea_capacidad": [capacidad_canal_m3s] * len(tiempos),
    }
