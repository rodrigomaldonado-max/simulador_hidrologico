from nicegui import ui
from sqlmodel import Session, select
from database import engine, init_db
from models import Cuenca, EscenarioSimulacion
from hydrology import calcular_hidrograma

init_db()


@ui.page("/")
def index():
    with Session(engine) as session:
        cuencas = session.exec(select(Cuenca)).all()

    cuencas_map = {c.id: c for c in cuencas}
    estado = {
        "cuenca_id": cuencas[0].id,
        "lluvia": 25.0,
        "saturacion": 40.0,
        "compuerta": 50.0,
        "ultimo_resultado": None,
    }

    ui.colors(primary="#0f766e", secondary="#0369a1", accent="#d97706")

    with ui.header().classes("items-center justify-between bg-teal-900 text-white px-6"):
        ui.label("Simulador Hidrológico y Gestión de Riego").classes("text-lg font-bold")
        ui.label("NiceGUI + SQLModel").classes("text-xs opacity-80")

    with ui.row().classes("w-full max-w-7xl mx-auto p-4 gap-6 no-wrap"):
        # PANEL IZQUIERDO: Controles de simulación
        with ui.card().classes("w-1/3 p-5 gap-4"):
            ui.label("Parámetros del Evento").classes("text-base font-bold text-slate-700")

            ui.select(
                options={c.id: c.nombre for c in cuencas},
                value=estado["cuenca_id"],
                label="Cuenca / Quebrada",
                on_change=lambda e: actualizar_estado("cuenca_id", e.value),
            ).classes("w-full")

            info_cuenca = ui.label().classes("text-xs text-slate-500")

            ui.separator()
            lbl_lluvia = ui.label("Intensidad de lluvia: 25 mm/h").classes("text-sm font-medium")
            ui.slider(
                min=0, max=120, step=1, value=25,
                on_change=lambda e: actualizar_estado("lluvia", e.value),
            ).classes("w-full")

            lbl_sat = ui.label("Saturación previa del suelo: 40%").classes("text-sm font-medium")
            ui.slider(
                min=0, max=100, step=5, value=40,
                on_change=lambda e: actualizar_estado("saturacion", e.value),
            ).classes("w-full")

            lbl_comp = ui.label("Apertura compuerta de riego: 50%").classes("text-sm font-medium")
            ui.slider(
                min=0, max=100, step=5, value=50,
                on_change=lambda e: actualizar_estado("compuerta", e.value),
            ).classes("w-full")

            ui.separator()
            nombre_input = ui.input(
                label="Nombre del escenario",
                placeholder="Ej. Tormenta Febrero - Compuerta 80%",
            ).classes("w-full")

            ui.button(
                "Guardar Escenario en Base de Datos",
                icon="save",
                on_click=lambda: guardar_escenario(),
            ).classes("w-full")

        # PANEL DERECHO: Resultados, Gráfico e Historial
        with ui.column().classes("w-2/3 gap-4"):
            # Tarjetas KPI
            with ui.row().classes("w-full gap-4"):
                with ui.card().classes("flex-1 p-4"):
                    ui.label("Caudal Neto en Cauce").classes("text-xs text-slate-500")
                    kpi_caudal = ui.label("0.0 m³/s").classes("text-2xl font-bold text-teal-800")

                with ui.card().classes("flex-1 p-4"):
                    ui.label("Derivado a Riego").classes("text-xs text-slate-500")
                    kpi_riego = ui.label("0.0 m³/s").classes("text-2xl font-bold text-sky-700")

                with ui.card().classes("flex-1 p-4"):
                    ui.label("Estado de Riesgo").classes("text-xs text-slate-500")
                    kpi_riesgo = ui.badge("NORMAL", color="green").classes("text-sm px-3 py-1 mt-1")

            alerta_banner = ui.label().classes("w-full p-3 rounded text-sm font-medium")

            # Gráfico Hidrograma
            with ui.card().classes("w-full p-4"):
                ui.label("Hidrograma Proyectado vs. Capacidad del Canal").classes("text-sm font-bold mb-2")
                chart = ui.echart({
                    "tooltip": {"trigger": "axis"},
                    "legend": {"data": ["Caudal Neto (m³/s)", "Capacidad Máxima (m³/s)"]},
                    "xAxis": {"type": "category", "data": []},
                    "yAxis": {"type": "value", "name": "m³/s"},
                    "series": [
                        {"name": "Caudal Neto (m³/s)", "type": "line", "smooth": True, "areaStyle": {}, "data": []},
                        {"name": "Capacidad Máxima (m³/s)", "type": "line", "lineStyle": {"type": "dashed", "color": "#dc2626"}, "data": []},
                    ],
                }).classes("w-full h-72")

            # Tabla de escenarios guardados
            with ui.card().classes("w-full p-4"):
                ui.label("Historial de Escenarios Guardados (SQLModel)").classes("text-sm font-bold mb-2")
                tabla = ui.table(
                    columns=[
                        {"name": "fecha", "label": "Fecha", "field": "fecha", "align": "left"},
                        {"name": "cuenca", "label": "Cuenca", "field": "cuenca", "align": "left"},
                        {"name": "escenario", "label": "Escenario", "field": "escenario", "align": "left"},
                        {"name": "lluvia", "label": "Lluvia (mm/h)", "field": "lluvia"},
                        {"name": "caudal", "label": "Caudal Neto", "field": "caudal"},
                        {"name": "riesgo", "label": "Riesgo", "field": "riesgo"},
                    ],
                    rows=[],
                ).classes("w-full")

    def recalcular():
        c = cuencas_map[estado["cuenca_id"]]
        info_cuenca.set_text(
            f"Área: {c.area_km2} km² | Capacidad segura: {c.capacidad_canal_m3s} m³/s | Tc: {c.tiempo_concentracion_min} min"
        )
        lbl_lluvia.set_text(f"Intensidad de lluvia: {estado['lluvia']} mm/h")
        lbl_sat.set_text(f"Saturación previa del suelo: {estado['saturacion']}%")
        lbl_comp.set_text(f"Apertura compuerta de riego: {estado['compuerta']}%")

        res = calcular_hidrograma(
            area_km2=c.area_km2,
            coef_base=c.coef_escorrentia_base,
            capacidad_canal_m3s=c.capacidad_canal_m3s,
            tiempo_conc_min=c.tiempo_concentracion_min,
            lluvia_mm_h=estado["lluvia"],
            saturacion_pct=estado["saturacion"],
            compuerta_riego_pct=estado["compuerta"],
        )
        estado["ultimo_resultado"] = res

        kpi_caudal.set_text(f"{res['caudal_neto']} m³/s")
        kpi_riego.set_text(f"{res['derivacion_riego']} m³/s")
        kpi_riesgo.set_text(res["riesgo"])

        colores = {"NORMAL": "green", "PRECAUCION": "orange", "DESBORDE": "red"}
        estilos_banner = {
            "NORMAL": "bg-emerald-50 text-emerald-800 border border-emerald-200",
            "PRECAUCION": "bg-amber-50 text-amber-800 border border-amber-200",
            "DESBORDE": "bg-red-50 text-red-800 border border-red-200",
        }
        kpi_riesgo.props(f"color={colores[res['riesgo']]}")
        alerta_banner.classes(replace=f"w-full p-3 rounded text-sm font-medium {estilos_banner[res['riesgo']]}")
        alerta_banner.set_text(res["observacion"])

        chart.options["xAxis"]["data"] = res["tiempos"]
        chart.options["series"][0]["data"] = res["serie_caudal"]
        chart.options["series"][1]["data"] = res["linea_capacidad"]
        chart.update()

    def actualizar_estado(clave, valor):
        estado[clave] = valor
        recalcular()

    def cargar_historial():
        with Session(engine) as session:
            filas = session.exec(
                select(EscenarioSimulacion).order_by(EscenarioSimulacion.fecha_creacion.desc())
            ).all()
            tabla.rows = [
                {
                    "fecha": f.fecha_creacion.strftime("%Y-%m-%d %H:%M"),
                    "cuenca": cuencas_map[f.cuenca_id].nombre,
                    "escenario": f.nombre_escenario,
                    "lluvia": f.intensidad_lluvia_mm_h,
                    "caudal": f"{f.caudal_neto_cauce_m3s} m³/s",
                    "riesgo": f.nivel_riesgo,
                }
                for f in filas
            ]
            tabla.update()

    def guardar_escenario():
        nombre = nombre_input.value.strip() or f"Simulación {estado['lluvia']} mm/h"
        res = estado["ultimo_resultado"]
        nuevo = EscenarioSimulacion(
            nombre_escenario=nombre,
            intensidad_lluvia_mm_h=estado["lluvia"],
            saturacion_suelo_pct=estado["saturacion"],
            apertura_compuerta_riego_pct=estado["compuerta"],
            caudal_pico_m3s=res["caudal_pico"],
            caudal_neto_cauce_m3s=res["caudal_neto"],
            nivel_riesgo=res["riesgo"],
            observacion=res["observacion"],
            cuenca_id=estado["cuenca_id"],
        )
        with Session(engine) as session:
            session.add(nuevo)
            session.commit()

        nombre_input.set_value("")
        cargar_historial()
        ui.notify("Escenario guardado correctamente", type="positive")

    recalcular()
    cargar_historial()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Simulador Hidrológico", host="0.0.0.0", port=8080, reload=False, show=False)
