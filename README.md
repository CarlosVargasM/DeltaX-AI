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
