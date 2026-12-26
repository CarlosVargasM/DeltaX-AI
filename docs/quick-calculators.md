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
