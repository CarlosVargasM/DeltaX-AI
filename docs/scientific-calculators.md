# Calculadoras de los modelos científicos

La calculadora llama al modelo nativo fijado en el catálogo. Mantener separados
el ejemplo original, la inferencia con datos compartidos y la agregación rápida
de resultados nativos previos. No usar factores ficticios, copias de maestros
ni sustituciones de modelos. El resultado público contiene indicador, valor (o
rango de escenarios) y unidad; la trazabilidad queda en la evidencia interna.

## Modelos ejecutados

* TimesFM 2.5, Chronos T5 small, Chronos 3 tiny, Moirai 2.0 small y Lag-Llama:
  cinco variantes (cuatro familias del catálogo). Ejecutan una predicción nueva
  de producción con la serie anual FAOSTAT compartida o de indicadores de
  EarthEngine con la serie mensual del territorio seleccionado.
* AquaCrop-OSPy, RothC_Py, Banana-N, DSSAT y SIMPLE: calculadoras con ejecución
  del ejemplo de referencia, y adaptadores de ejecución territorial que reciben
  sus entradas nativas de un proveedor interno. La conexión de DSSAT ejecuta dos escenarios con clima regional y SoilGrids.
  Los otros cuatro modelos requieren aún preparar las entradas territoriales
  apropiadas. No se presenta como completada.
* DynACof y CAF2021: cálculo rápido de una anualidad completa utilizando los CSV
  diarios de la ejecución R nativa existente, comprobando hashes. No se ejecuta
  de nuevo R para una consulta rápida. Los resultados distinguen GPP, NPP y
  variación de carbono del sistema, nunca emisiones evitadas o créditos.

## Ejecución

Instalar las dependencias de cada modelo en los entornos ya documentados en
[external-integrations.md](external-integrations.md). No se mezclan los
entornos de inferencia.

```sh
python -m calculators.scientific "TimesFM 2.5" production 500 café "El Salvador" --year 2027
python -m calculators.scientific "Chronos 3 tiny" territorial SV-05 ndvi_mean 2027-01
python -m calculators.scientific "Moirai 2.0 small" reference SV-05
python -m calculators.scientific RothC_Py reference --source-dir /ruta/RothC_Py
python -m calculators.scientific AquaCrop-OSPy reference
python -m calculators.scientific Banana-N reference --source-dir /ruta/ag-cube-cm
python -m calculators.scientific DSSAT reference
python -m calculators.scientific SIMPLE reference --source-dir /ruta/SIMPLE_crop_model
```

La API Python `evaluate` proporciona resultado y trazabilidad; `calculate`
devuelve solo el resultado. Los proveedores se configuran internamente, nunca
se piden al usuario final. Para los modelos de procesos, el proveedor prepara
las entradas precisas de cada motor, indicando sus fuentes, parámetros y
alcance. No se deduce manejo agronómico de un nombre de país.

Para café, el proveedor entrega el manifiesto de la zona y el artefacto de su
ejecución nativa, sin guardar copias en AI. Para la consulta rápida de una
superficie arbitraria se conserva el rango de escenarios disponibles, sin
inventar proporciones entre ellos. El modelo original DynACof documenta GPP y
NPP en g C/m²/día; se suman los días del año y se convierte a toneladas de CO₂.
CAF2021 usa las unidades del archivo nativo: C_f, CT_f y Csoil_f en kg C/m².
Se compara 1 de enero a 1 de enero siguiente y se convierte su diferencia a
toneladas de CO₂. Son indicadores diferentes; NPP no es secuestro permanente
y una diferencia de stock del sistema no es un inventario de GEI certificado.

```python
from calculators.coffee_scientific import calculate
# El servicio resuelve por modelo y territorio el manifiesto y ZIP de origen.
result = calculate("CAF2021", 500, "SV-05", provider=artifact_provider, year=2025)
```

Los números de 2025 se calcularon a partir de las cuatro simulaciones
regionales, no del antiguo piloto de 10 ha ni de mediciones de una parcela de
500 ha. El rango no es un intervalo de confianza.

## Evidencia de esta ejecución

[Resultados numéricos y evidencia](../validation/scientific_calculators_20261226.json).
Los otros candidatos del catálogo y metodologías conservan su estado actual:
no se les declara calculadora implementada por existir una referencia. Las
pruebas de equivalencia y de transferencia territorial son resultados separados,
sujetos a revisión del responsable del proyecto.

### CR2024 — edad equivalente del café

`coffee_growth_age(altura_m, diámetro_cm, cultivo)` utiliza directamente
`growth_logistic.estimate` de DeltaX-CoffeeProbability, con ese repositorio
en el entorno del servicio. Conserva sólo los escenarios que están dentro de
las 24–218 semanas del estudio original. Reejecutó los 16 casos de comparación
publicados de Comasagua, con igualdad numérica exacta, sin confundir edad
equivalente por tamaño con edad cronológica ni medición de SV-05.


### DSSAT con datos numéricos de la zona

`integrations.scientific_inputs.dssat_provider` consume el archivo nativo de
clima regional utilizado por CoffeeProbability y el perfil de SoilGrids
compartido por EarthEngine. Se ejecutaron dos escenarios de maíz en 500 ha
hipotéticas con clima 2025, seis capas de suelo y propiedades hidráulicas
estimadas por Rosetta3 0.3.2. Se resolvió la incompatibilidad entre la API
Rosetta instalada y DSSATTools 2.1.6 usando propiedades explícitas calculadas
con Rosetta3 y van Genuchten (la presión se convierte de kPa a cm de agua).
El modelo DSSAT ejecuta su núcleo original. La fecha de siembra (1 de mayo de
2025), cultivar 990002 y elevación de referencia son parámetros del escenario,
no observaciones de manejo agrícola. Salieron 3355,5 y 4412,0 t de materia seca
de grano para las dos celdas meteorológicas. No es medición ni predicción
calibrada del cultivo efectivamente presente en SV-05.


## Ampliación — 27 de diciembre

Tres nuevas calculadoras científicas accesibles por la misma API
`calculators.scientific.evaluate` / `calculate`. Las entradas públicas
son área, cultivo y ubicación; el proveedor interno suministra los parámetros
de cada modelo y su procedencia. No hay coeficientes preasignados a un país.

| Modelo | Prueba original ejecutada | Alcance |
|---|---|---|
| ICBM (1997) | Equilibrio +N +paja: joven 0,35625; antiguo 5,88843 kg C/m². Valores publicados redondeados: 0,356 y 5,89. Ocho tratamientos de la tabla 1 ejecutados. | Ecuaciones originales, no ajuste a parcelas locales. |
| Yasso20 | 25 valores de cinco pools × cinco filas: error absoluto máximo 3,75e-12 con parámetros históricos del paquete oficial. | Solución matricial. El archivo de parámetros más reciente no reproduce el resultado antiguo (diferencia máxima 8,61918); ambas ejecuciones quedan registradas. |
| InVEST Carbon | Prueba oficial: 0,86 t C inicial, 0,28 t C final, −0,58 t C. | Agregación matemática exacta de los cuatro pools; no ejecución GIS nativa. La instalación de natcap.invest falló al no existir gdal-config. |

Las pruebas de referencia son reproducibles:

```sh
python -m calculators.scientific ICBM reference
python -m calculators.scientific Yasso reference
python -m calculators.scientific InVEST reference
python -m unittest discover -s tests -p 'test_*carbon*.py' -v
python -m unittest discover -s tests -p 'test_yasso_calculator.py' -v
```

El cálculo territorial no usa los parámetros de los experimentos como
sustituto de datos locales. ICBM requiere partición joven/antiguo, aportes y
factores de ambiente/humificación; Yasso requiere composición AWENH inicial y
de aportes; InVEST requiere superficies comparables por cobertura y los
cuatro pools de carbono. La disponibilidad de suelo agregado o biomasa
satélite por sí sola no acredita estas entradas. Se conserva la evidencia
en [carbon_calculators_20261227.json](../validation/carbon_calculators_20261227.json).

### QUEFTS (base de QUEFTS + ML)

Se compila el C++ original separado del paquete Rquefts, con los tres blobs
verificados de la revisión `171321e4b39dab63d69a8d949c327d01c54677e3`.
El adaptador no redistribuye el motor. Se reproducen las doce salidas del
ejemplo de Regional Agronomy (rendimiento de órgano cosechado 3756,94929 kg/ha;
error absoluto máximo 0,00000425). No se afirma que la variante ML esté
identificada o integrada.

```sh
git clone https://github.com/cropmodels/Rquefts /ruta/Rquefts
git -C /ruta/Rquefts checkout 171321e4b39dab63d69a8d949c327d01c54677e3
python -m calculators.scientific QUEFTS reference --source-dir /ruta/Rquefts
DELTAX_QUEFTS_SOURCE=/ruta/Rquefts python -m unittest discover -s tests -p test_quefts_calculator.py -v
```

El servicio compila una vez `calculators.quefts.build`; después usa el
ejecutable para consultas rápidas. El proveedor interno aporta suministro
N/P/K, recuperación de fertilizante, parámetros del cultivo, biomasa
alcanzable, longitud de temporada y aplicaciones de fertilizantes. SoilGrids
no contiene por sí mismo las mediciones de P-Olsen y K intercambiable
necesarias para inferir el suministro con las ecuaciones originales.
[Resultados](../validation/quefts_20261227.json).

### CBM-CFS3, CLIMADA y Oasis LMF — ampliación adicional

Entornos separados, dependencias fijadas en `requirements/cbm-cfs3.txt`,
`requirements/climada.txt` y `requirements/oasis.txt`. No se distribuyen
los datos originales ni se copian maestros. CLIMADA requiere GDAL nativo;
se ejecutó con Python 3.13 y las bibliotecas GDAL 3.10.3 ya instaladas en el
sistema, pyproj compatible y wrapt < 2.

| Motor | Ejecución numérica real | Alcance de la regresión |
|---|---|---|
| CBM-CFS3 / libcbm 2.10.4 | Tutorial 2, 200 pasos, 40.401 filas, −11.361,88447 t CO₂/año de cambio ecosistémico en el año 1 | 25 valores originales de la tabla de pools iniciales, máximo error 0,00000120 t C. La variación anual es el resultado nuevo calculado, no un valor independiente de la tabla publicada. |
| CLIMADA 6.2.0 | Fixture oficial: 50 unidades/año; demo Florida de 216 eventos: 76.747.878,57 USD/año | 500 celdas de matriz y métricas originales verificadas; la demo de Florida se ejecutó con los archivos originales de la distribución, sin comparar su AAI con un valor publicado independiente. |
| Oasis LMF 2.5.10 | 500 unidades monetarias/año, media analítica y muestreada, desviación 0 | Caso sintético original de dos períodos ejecutado con aalpy. No se obtuvo la pareja de binarios grandes de la prueba golden; no se afirma que un modelo regional de peligros haya sido ejecutado. |

```sh
python -m calculators.scientific CBM-CFS3 reference
python -m calculators.scientific CLIMADA reference
python -m calculators.scientific "Oasis LMF" reference
```

Las consultas territoriales resuelven internamente inventario, curvas de
crecimiento y base de parámetros regionales (CBM-CFS3); exposición, eventos
de peligro y vulnerabilidad (CLIMADA); y archivos nativos de pérdidas y
ocurrencias con cobertura y moneda documentadas (Oasis). No se aplica la
base canadiense del tutorial a cafetales tropicales ni se deduce una pérdida
por clima de la superficie únicamente. Las pruebas de transferencia a las
zonas de DeltaX siguen pendientes para estos motores.

Evidencia: [CBM-CFS3](../validation/cbm_20261227.json),
[CLIMADA](../validation/climada_20261227.json) y
[Oasis](../validation/oasis_20261227.json).

### 3-PG (3-PG2Py)

Motor publicado GPL-3.0, ejecutado sin modificar, fijado en
[xdsongy/3-PG2Py@5f1daba](https://github.com/xdsongy/3-PG2Py/tree/5f1daba7d47d45ecff0f358cbf64774cd0bdd840);
[artículo científico](https://doi.org/10.1016/j.envsoft.2022.105358).
Instalar `requirements/threepg.txt` y obtener el checkout del commit exacto como
dependencia externa. No se redistribuye aquí su código ni se altera su modelo.
Ejecutar:

```bash
python -m calculators.scientific 3-PG reference --source-dir /ruta/3-PG2Py
```

Se ejecutaron los dos sitios originales por 50 años (596 filas mensuales cada
uno), reproduciendo 36 números del manual, página 3, con error máximo absoluto
de 2.1e-11. Site1 retorna 8.812285963575277 m³/ha/año de variación de volumen
en pie entre los años 49 y 50; Site2, 6.32963218596155 m³/ha/año.
La comparación numérica independiente y los hashes de las entradas se
encuentran en `validation/threepg_20261227.json`.
El proveedor interno debe construir el archivo XLS nativo con parámetros
forestales, meteorología, suelo y sitio regionales, y suministrar la fracción
de área de cada sitio representativo. La salida es la variación de volumen
en pie en m³/año, no captura neta de CO₂. Esta variante no es 3-PGmix.

### MINIPb (carbono orgánico)

Ecuación monocomponente publicada por Yang y Janssen
([DOI](https://doi.org/10.1046/j.1365-2389.2000.00319.x)); parámetros y
resultados del [informe Alterra 1726](https://edepot.wur.nl/15401),
sección 4.2.2, tabla 6 y recuadro 2. Se implementa la ecuación del carbono
restante, la acumulación por aporte continuo, el equilibrio y la agregación
de cohortes para una variación anual en t C/año, bajo condiciones constantes
y parámetros regionales verificados. No se pretende implementar aún las
extensiones de nitrógeno/fósforo.

```bash
python -m calculators.scientific MINIP reference
```

Se reprodujeron seis valores redondeados de C_E y C(1), para paja, abono
verde y estiércol. Para el aporte publicado de 2.000 kg C/ha/año de paja, el
primer año calculado es 895,6903 kg C/ha. El recuadro 2 reporta 15.331 kg C/ha,
aunque sus términos impresos suman 15.395 kg C/ha (diferencia +64). Con
precisión completa desde los parámetros impresos se obtienen 15.405,1552
kg C/ha. No se ajustaron parámetros para forzar una coincidencia.
Evidencia: `validation/minip_20261227.json`.
