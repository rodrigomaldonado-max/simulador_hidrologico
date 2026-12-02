import os
from sqlmodel import SQLModel, Session, create_engine, select
from models import Cuenca

RUTA_BASE_DATOS = os.getenv("DB_PATH", "hidrologia.db")

engine = create_engine(f"sqlite:///{RUTA_BASE_DATOS}", echo=False)


def init_db():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if not session.exec(select(Cuenca)).first():
            cuencas_iniciales = [
                Cuenca(
                    nombre="Quebrada Taquiña (Tramo Medio)",
                    area_km2=18.5,
                    coef_escorrentia_base=0.45,
                    capacidad_canal_m3s=32.0,
                    tiempo_concentracion_min=40,
                ),
                Cuenca(
                    nombre="Cuenca Chocaya - Canal Principal",
                    area_km2=26.0,
                    coef_escorrentia_base=0.40,
                    capacidad_canal_m3s=45.0,
                    tiempo_concentracion_min=55,
                ),
                Cuenca(
                    nombre="Subcuenca Pairumani - Riego",
                    area_km2=11.2,
                    coef_escorrentia_base=0.35,
                    capacidad_canal_m3s=18.0,
                    tiempo_concentracion_min=30,
                ),
            ]
            session.add_all(cuencas_iniciales)
            session.commit()
