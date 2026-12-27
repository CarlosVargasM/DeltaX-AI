# DeltaX-AI

Motor transversal independiente de inteligencia artificial, modelos predictivos, simulación científica y agentes para investigación no comercial de DeltaX en El Salvador, Perú, República Dominicana y Panamá.

Página: https://carlosvargasm.github.io/DeltaX-AI/ — pronósticos por territorio, error medido de cada modelo y catálogo.

## Catálogo y evidencia

- [Catálogo de 67 referencias](registry/models.json): 47 principales, 17 complementarias, TradingAgents y 2 modelos preexistentes de CoffeeProbability. Diferencia modelos, fuentes, herramientas y metodologías; no supone aprobación institucional ni ejecución automática.
- [Validaciones](validation/README.md): resultados reproducibles y límites de interpretación.
- [Integraciones y pendientes](docs/external-integrations.md).

## Datos territoriales

`integrations/territorial.py` lee las series mensuales que DeltaX-EarthEngine publica para cada territorio del maestro de DeltaX-MRV y las entrega a `models/forecasting/run.py`. No guarda copias; omite el mes en curso y rechaza series con huecos.

`validation/territorial_benchmark.py` compara los modelos con meses que no han visto, en todos los territorios con historia continua suficiente. El flujo `territorial-benchmark.yml` lo ejecuta y publica `validation/forecast_territories.json`, que incluye los territorios excluidos y el motivo.

## Ejecución

`python -m unittest discover -s tests -v` ejecuta pruebas de contratos y regresión sin servicios externos. Las inferencias requieren sus dependencias separadas; consultar `requirements/` y los comandos documentados. No se duplican bases numéricas ni pesos. No se configura ningún servicio pagado automáticamente.

## Calculadoras de demostración

[Uso simple](docs/quick-calculators.md): dos datos numéricos por cálculo, o territorio e indicador para consultar SoilGrids. El resultado visible contiene únicamente indicador, valor y unidad. Las diez operaciones rápidas son cálculos independientes (no se presentan como nuevas IA); los modelos nativos conservan sus adaptadores propios. Los parámetros adicionales de una consulta basada en cultivo/ubicación se resuelven internamente mediante un proveedor de datos configurable, no por supuestos silenciosos.

El perfil SoilGrids se consume directamente del archivo numérico compartido en EarthEngine, sin replicarlo en este repositorio. La comprobación de la fuente vigente está en `validation/soilgrids_shared_results_20261226.json`.

La vía automática de demostración `calculators.automatic` usa los archivos FAOSTAT de referencia publicados por FinancialIntelligence (producción/superficie y precios de productor), WFP, el maestro MRV y los indicadores de EarthEngine. Permite solicitar, por ejemplo, superficie + cultivo + país y obtener producción, ingresos de referencia o pronóstico con el motor configurado internamente.

### Calculadoras de demostración

La interfaz [Calculadoras inteligentes](demo.html) integra producción, pronóstico,
variabilidad, ingresos, costos, vegetación, biomasa, suelo, clima y emisiones.
Las entradas son datos sencillos; las fuentes se resuelven internamente.
Ver [contratos y alcances](docs/quick-calculators.md).


### Calculadoras científicas por modelo

[Motor nativo y calculadoras de café](docs/scientific-calculators.md).
[Resultados de ejecución](validation/scientific_calculators_20261226.json).
Las variantes de predicción ejecutan inferencia con la fuente compartida; los
modelos de procesos ejecutan sus ejemplos originales y requieren un proveedor
de datos territoriales apropiado. No se sustituyen por las operaciones rápidas.


Ampliación de 27-12-2026: ICBM, Yasso20 e InVEST Carbon (agregación
numérica), con [regresiones de los datos originales](validation/carbon_calculators_20261227.json)
y proveedores internos de entradas por territorio. Los alcances y las
diferencias de versiones se documentan; no se infieren parámetros territoriales
ausentes.

También se incorporó el núcleo C++ de QUEFTS como dependencia externa fijada
y verificada, con [12 salidas originales reproducidas](validation/quefts_20261227.json).
La variante combinada con ML se mantiene diferenciada.

Motores adicionales ejecutados: CBM-CFS3 (libcbm), CLIMADA y Oasis LMF
(AAL nativo). Véase el alcance y los resultados de sus pruebas originales
en [calculadoras científicas](docs/scientific-calculators.md).

3-PG2Py: [motor forestal publicado, dos sitios de referencia
reproducidos](validation/threepg_20261227.json) y calculadora de variación anual
de volumen en pie; usa entradas territoriales nativas.

MINIPb: [ecuaciones publicadas de carbono orgánico y seis resultados
reproducidos](validation/minip_20261227.json); se documenta por separado
una discrepancia aritmética del informe de referencia. N/P sigue pendiente.
