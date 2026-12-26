# Calculadoras rápidas de demostración

La experiencia de demostración presenta únicamente los dos o tres datos necesarios y el resultado. La procedencia, los parámetros de los modelos y las comprobaciones quedan en el motor. Los adaptadores científicos existentes se conservan.

```sh
python -m calculators.quick list
python -m calculators.quick production 500 2
python -m calculators.quick water_volume 20 35
python -m calculators.quick soil SV-05 soc
```

Los ejemplos numéricos son entradas de prueba, no estimaciones observadas de San Carlos Dos. Las diez operaciones rápidas constituyen un catálogo separado de las 67 referencias externas. Son operaciones aritméticas, no modelos predictivos nuevos ni resultados de entrenamiento. El resultado de carbono diferenciado es el cambio de un stock comparable durante un año, no captura bruta ni créditos certificados. El valor monetario queda en la moneda de entrada: no se convierte sin datos históricos de tipo de cambio.

## Integración

`calculators.quick.calculate(id, first, second)` devuelve únicamente la métrica, el valor y la unidad. `resolve_and_calculate(id, area_ha, crop, location, resolver=...)` permite que una interfaz solicite solo superficie, cultivo y ubicación; inyectar el proveedor interno que extrae las dos entradas compatibles y una referencia de fuente. Los proveedores de referencia de rendimiento y precios se conectaron desde FinancialIntelligence para los países con datos publicados. Los factores de emisiones y costos no tienen cobertura automática universal; la consulta sin datos compatibles no inventa un resultado.

`calculators.quick.soil(territory, indicator)` usa el archivo SoilGrids de EarthEngine; devuelve el promedio predicho de la celda del punto de referencia para 0–5 cm, no el promedio territorial ni una medición de campo. En caso de ausencia, devuelve null. `integrations.soilgrids.profile` entrega internamente los seis intervalos de profundidad, unidades y procedencia, incluidas las predicciones Q0.05 y Q0.95. No se vuelven a aplicar divisores a los datos publicados.

El propósito es demostración e investigación no comercial. Los cálculos no son una certificación ambiental o jurídica.

El adaptador `calculators.quick.forecast(territory, variable, months=6)` conecta las series del maestro con el motor de predicción existente y usa el modelo configurado internamente (Chronos 3 Tiny por defecto). El consumidor recibe únicamente los meses pronosticados y sus valores/unidad. Las dependencias y pesos del modelo se instalan en el entorno de ejecución. La prueba de contrato de este acceso rápido utiliza la referencia de persistencia; no equivale a una nueva inferencia de Chronos.

## Cálculo automático conectado a fuentes compartidas

`calculators.automatic.calculate(operation, *inputs)` ofrece tres datos visibles para producción, bandas históricas, ingreso bruto de productor y valor mayorista; dos para precio mayorista, perfil superficial de suelo y pronóstico NDVI publicado. La vegetación y biomasa aceptan un territorio y mes opcional. Los datos nunca se copian al repositorio AI.

```sh
python -m calculators.automatic production 500 café "El Salvador"
python -m calculators.automatic production_bands 500 cacao Perú
python -m calculators.automatic producer_revenue 500 café "El Salvador"
python -m calculators.automatic production_forecast 500 café "El Salvador"
python -m calculators.automatic market_price "maíz blanco" "El Salvador"
python -m calculators.automatic soil "San Carlos Dos" soc
```

La producción de referencia usa la última relación producción/superficie cosechada nacional de FAOSTAT QCL; no la sustituye por un supuesto de finca. Las bandas resumen las cinco últimas observaciones disponibles por defecto (configurable internamente). El ingreso bruto usa producción y precio anual de productor FAOSTAT reportado directamente en USD del mismo año más reciente común: no usa exportaciones, mayoreo ni conversiones monetarias. Los precios mayoristas WFP utilizan observaciones reales compatibles del último día disponible; se conserva la moneda original. La fecha es parte del resultado para evitar presentar un dato histórico como vigente. 
El pronóstico anual usa los modelos nativos ya integrados, con los rendimientos históricos anuales del cultivo y país, y año objetivo configurable internamente (siguiente año calendario por defecto). Requiere el entorno del modelo y no representa un pronóstico calibrado a la finca. No es ejecutado automáticamente mediante GitHub Actions en consultas de usuario; el flujo de trabajo añadido solo verifica inferencia de desarrollo.
La evidencia de los casos con fuentes reales está en `validation/automatic_calculators_20261226.json`; el motor puede emitir una explicación mínima de disponibilidad cuando un producto o año no existe.

Evidencia de inferencia nativa: `validation/automatic_production_forecast_20261226.json` conserva los 32 resultados de Chronos 3 Tiny y TimesFM 2.5 para cuatro productos, cuatro países y 2027. Se recuperó el artefacto de GitHub Actions de la prueba exitosa; no son resultados de validación territorial ni de precisión fuera de muestra.

## Demostración transversal (26-12-2026)

La página [demo.html](../demo.html) ofrece 12 calculadoras con 1–3 entradas
de actividad o ubicación. No pide modelos, factores, fechas de referencia,
parámetros ni credenciales. El navegador consulta los maestros compartidos y
usa el pronóstico 2027 ya ejecutado de Chronos 3 tiny; no lanza workflows ni
afirma ejecutar inferencia nueva. Los cálculos restantes son directos.

Nuevas operaciones de Python:

| Operación | Entradas | Resultado |
|---|---|---|
| cost | ha, cultivo, país/territorio | costo normativo PAB, rango si hay varios sistemas comparables |
| yield_risk | cultivo, país/territorio | CV poblacional del rendimiento nacional, últimas cinco observaciones, no probabilidad |
| soil_water | ha, territorio | m³ de capacidad estimada disponible entre 33 y 1500 kPa, suelo de 0–30 cm |
| weather_vpd | territorio | kPa, estación de referencia más próxima del mismo país con T y Td en el mismo reporte |
| nitrogen_emissions | ha, kg N/ha aplicado | tCO₂e de N₂O directo asociado a ese N, no huella completa |

La referencia MIDA de FinancialIntelligence procede del artefacto 17855721174,
sin duplicar datos de origen; usa la línea explícita COSTO TOTAL, no mezcla
ciclos ni edades, y para plurianuales presenta únicamente el primer año.
SoilGrids se lee de EarthEngine y representa un punto de referencia, no
una medición predial ni el agua actualmente almacenada. Se aplica Saxton y
Rawls (2006), DOI 10.2136/sssaj2005.0117; OM estimada como SOC × 1,724 en
unidades comparables; no se aplican correcciones por grava ni densidad.
DPV se calcula con la ecuación de tensión de vapor de FAO-56, NOAA METAR /
IMHPA WIS2, con identificación y hora de estación. N₂O usa EF1 agregado
IPCC 2019, vol. 4 c.11 tabla 11.1 y GWP100 AR6 WGIII anexo II tabla 9.

Validación registrada en [impact_demo_20261226.json](../validation/impact_demo_20261226.json):
79 consultas con fuentes reales, 75 ejecutadas y 4 sin datos de suelo.
79/79 coincidieron entre Python y el motor JavaScript (incluyendo las 4
sin referencia). No son validaciones agronómicas de campo. Las pruebas
unitarias cubren el cálculo y el comportamiento sin sustitución de fuente.
