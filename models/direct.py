"""Independent execution of native scientific calculators, without a forecasting engine."""
from importlib import import_module

def execute(calculator, parameters):
    """Pass original named parameters unchanged to an installed native adapter."""
    if isinstance(calculator, str):
        module, name = calculator.split(":", 1)
        calculator = getattr(import_module(module), name)
    if not callable(calculator):
        raise TypeError("Calculator must be callable")
    return calculator(**parameters)
