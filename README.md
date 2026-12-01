# BiciRadar Bogotá

Monitor abierto de disponibilidad de bicicletas en Bogotá: inventarios GBFS, histórico de estaciones, dashboard y futura predicción.

## Estado

En desarrollo. No se han entrenado probabilidades calibradas ni se puede rastrear un viaje individual desde GBFS.

## Componentes

- Collector: snapshots de inventario con timestamps.
- PostgreSQL: almacenamiento persistente.
- Streamlit: estaciones, mapa, serie histórica.
- Próximo: modelos temporales y relaciones espaciotemporales.

Fuente prevista: https://bogota.publicbikesystem.net/customer/gbfs/v3.0/gbfs.json
