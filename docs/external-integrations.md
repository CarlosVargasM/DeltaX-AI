# Integración y validación de modelos externos

Fecha: 25 de diciembre de 2026 (Chile). Uso de investigación y demostración no comercial. Cada entrada del catálogo conserva el enlace, la trazabilidad disponible y estados separados de acceso a fuente, integración y prueba. Una licencia de código no prueba la licencia de pesos/datos ni certificación por una institución.

## Motores ejecutados

| Motor | Prueba real | Referencia |
|---|---|---|
| TimesFM 2.5 | Pronóstico NDVI con holdout MRV | `validation/forecast_results_20261225.json` |
| Chronos T5 small | Mismo holdout | idem |
| Chronos 3 tiny | Error inicial de dimensiones reparado; mismo holdout | idem |
| Moirai 2.0 small | Mismo holdout, ambiente separado; pesos CC BY-NC 4.0 | idem |
| AquaCrop-OSPy 3.1.2 | Seis temporadas de trigo, datos de referencia Túnez | `validation/scientific_results_20261225.json` |
| RothC_Py | Coincidencia numérica con 70 filas anuales/equilibrio y 828 mensuales oficiales | idem |
| Banana-N | 5/5 checks upstream y ejecución de 52 semanas vía adaptador (datos sintéticos del ejemplo) | idem |
| DSSATTools 2.1.6 | Ejecutable DSSAT: simulación maíz con meteorología sintética, 109 filas PlantGro | idem |

No se considera validación agronómica/climática de un territorio. AquaCrop-OSPy no es la versión oficial FAO; FAO v7.3 está identificada en https://github.com/un-fao/fao-AquaCrop pero no se pudo recuperar su código con el conector. En Banana-N, el diagnóstico upstream sobre `planting_date` y `fertilizer_schedule` está desactualizado (se revisó el código); la densidad por defecto permanece y debe comprobarse antes de uso territorial. Los pesos Moirai permiten investigación no comercial bajo su licencia y requieren atribución.

## Reproducción local

Usar entornos virtuales separados. Para TimesFM/Chronos instalar `torch==2.9.1+cpu` desde el índice CPU de PyTorch y `pip install -r requirements/forecast.txt`. Para Moirai instalar `torch==2.4.1+cpu` y `pip install -r requirements/moirai.txt` en otro entorno. No se ejecutan llamadas a APIs de pago.

```sh
python -m validation.forecast_benchmark /ruta/monthly-history-total.csv --models persistence seasonal_naive 'TimesFM 2.5' 'Chronos T5 small' 'Chronos 3 tiny' --output forecast.json
# En el entorno Moirai:
python -m validation.forecast_benchmark /ruta/monthly-history-total.csv --models 'Moirai 2.0 small' --output moirai.json
```

La fuente exacta del CSV está en el resultado de validación. El benchmark no interpola meses faltantes y solo usa diciembre 2022 a mayo 2025. Los meses de baja cobertura quedan explícitos; no se pretende un ranking general. Se solicita `--local-files-only` para repetir sin descargar pesos, cuando estos ya están disponibles.

Para modelos científicos, instalar `requirements/science.txt`, obtener la fuente upstream fijada de RothC_Py y de ag-cube-cm, con sus ejemplos. DSSATTools usa su entorno `requirements/dssat.txt`.

```sh
python -m validation.scientific_benchmark AquaCrop-OSPy --output aqua.json
python -m validation.scientific_benchmark RothC_Py --rothc-dir /ruta/RothC_Py --output rothc.json
python -m validation.scientific_benchmark Banana-N --banana-dir /ruta/ag-cube-cm --output banana.json
python -m validation.scientific_benchmark DSSAT --output dssat.json
```

## TradingAgents

La arquitectura actual publicada migró a una CLI TypeScript. `@tauric/tradingagents@1.0.4` fue instalado y su `--version` y `--help` comprobados. El adaptador de CLI invoca `--prompt`/`--json` con modelo explícito, sin seleccionar proveedores automáticamente. El adaptador Python se conserva para la revisión 0.7.1 (commit en catálogo). No se ejecutó inferencia LLM ni consulta a fuentes de mercado; no se autorizó gasto. El coordinador multiagente propio sigue siendo independiente.

## Siguiente ejecución

1. Localizar implementaciones CAF2021 y SIMPLE (documentadas por ag-cube-cm pero sin módulos específicos en el árbol inspeccionado), FAO v7.3, y Lag-Llama. Validar accesibilidad/versión/licencia antes de invocar.
2. Completar las verificaciones de FIDA, FAO, WFP, NASA, ECMWF, NOAA y otros: código, datos, pesos y ejemplos. Para plataformas y metodologías implementar interfaces de datos/validación, no simular una IA inexistente. AIFS tiene un motor relacionado de inferencia (Anemoi) verificado; faltan pesos/configuración concretos.
3. Llevar los motores de agricultura y carbono a datos numéricos reales del maestro DeltaX; obtener clima, suelo y manejo con unidades y procedencia; calibrar en territorios autorizados y evaluar fuera de muestra. Reusar SoilGrids de EarthEngine, no duplicar.
4. Integrar comunicación con repositorios DeltaX, agentes especializados y pruebas de regresión/robustez. No usar GitHub Actions para consultas de usuarios.
