from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, Relationship


class Cuenca(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(index=True, unique=True)
    area_km2: float = Field(gt=0, description="Área de captación en km²")
    coef_escorrentia_base: float = Field(ge=0.1, le=0.95)
    capacidad_canal_m3s: float = Field(gt=0, description="Caudal máximo seguro en m³/s")
    tiempo_concentracion_min: int = Field(gt=0, default=45)

    simulaciones: list["EscenarioSimulacion"] = Relationship(back_populates="cuenca")


class EscenarioSimulacion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    fecha_creacion: datetime = Field(default_factory=datetime.now)
    nombre_escenario: str
    intensidad_lluvia_mm_h: float = Field(ge=0, le=200)
    saturacion_suelo_pct: float = Field(ge=0, le=100)
    apertura_compuerta_riego_pct: float = Field(ge=0, le=100)

    # Resultados calculados
    caudal_pico_m3s: float
    caudal_neto_cauce_m3s: float
    nivel_riesgo: str  # NORMAL, PRECAUCION, DESBORDE
    observacion: str

    cuenca_id: int = Field(foreign_key="cuenca.id")
    cuenca: Optional[Cuenca] = Relationship(back_populates="simulaciones")
