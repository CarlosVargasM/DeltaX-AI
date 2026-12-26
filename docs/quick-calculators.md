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

`calculators.quick.calculate(id, first, second)` devuelve únicamente la métrica, el valor y la unidad. `resolve_and_calculate(id, area_ha, crop, location, resolver=...)` permite que una interfaz solicite solo superficie, cultivo y ubicación; inyectar el proveedor interno que extrae las dos entradas compatibles y una referencia de fuente. No hay proveedor universal de rendimiento, precios ni emisiones conectado aún; la consulta sin datos compatibles no inventa un resultado.

`calculators.quick.soil(territory, indicator)` usa el archivo SoilGrids de EarthEngine; devuelve el promedio predicho de la celda del punto de referencia para 0–5 cm, no el promedio territorial ni una medición de campo. En caso de ausencia, devuelve null. `integrations.soilgrids.profile` entrega internamente los seis intervalos de profundidad, unidades y procedencia, incluidas las predicciones Q0.05 y Q0.95. No se vuelven a aplicar divisores a los datos publicados.

El propósito es demostración e investigación no comercial. Los cálculos no son una certificación ambiental o jurídica.

El adaptador `calculators.quick.forecast(territory, variable, months=6)` conecta las series del maestro con el motor de predicción existente y usa el modelo configurado internamente (Chronos 3 Tiny por defecto). El consumidor recibe únicamente los meses pronosticados y sus valores/unidad. Las dependencias y pesos del modelo se instalan en el entorno de ejecución. La prueba de contrato de este acceso rápido utiliza la referencia de persistencia; no equivale a una nueva inferencia de Chronos.
