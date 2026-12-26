"""Independent, no-training demonstration calculations.

The public result is intentionally just value, unit and a short metric label.
Calculations are transparent physical/accounting identities, not external AI models.
Sources and model context stay in the calling service.
"""
import argparse
import json
import math

def _number(x, *, nonnegative=False):
    if isinstance(x, bool):
        raise ValueError('Se requiere un número')
    x = float(x)
    if not math.isfinite(x) or (nonnegative and x < 0):
        raise ValueError('Valor numérico inválido')
    return x

def _n(x):
    return _number(x, nonnegative=True)

def _ratio(a,b):
    a,b=_n(a),_n(b)
    if b == 0:
        raise ValueError('El divisor debe ser mayor que cero')
    return a/b

def _ndvi(nir,red):
    nir,red=_n(nir),_n(red)
    if nir+red==0:
        raise ValueError('Reflectancias sin señal')
    return (nir-red)/(nir+red)

def _loss(value,percentage):
    percentage=_n(percentage)
    if percentage>100:
        raise ValueError('Probabilidad entre 0 y 100')
    return _n(value)*percentage/100

# id: (label, domain, two public input labels, result unit, callable)
QUICK = {
    'production': ('Producción estimada','agriculture',('Superficie (ha)','Rendimiento (t/ha)'),'t',lambda a,b:_n(a)*_n(b)),
    'revenue': ('Ingreso bruto','economy',('Producción (t)','Precio por tonelada'),'moneda de entrada',lambda a,b:_n(a)*_n(b)),
    'margin': ('Margen bruto','economy',('Ingresos','Costos variables'),'moneda de entrada',lambda a,b:_number(a)-_n(b)),
    'water_productivity': ('Productividad del agua','water',('Producción (kg)','Agua utilizada (m³)'),'kg/m³',_ratio),
    'water_volume': ('Volumen de agua','water',('Superficie (ha)','Lámina de agua (mm)'),'m³',lambda a,b:_n(a)*_n(b)*10),
    'ndvi': ('Índice de vegetación','environment',('Reflectancia infrarroja cercana','Reflectancia roja'),'1',_ndvi),
    'annual_carbon_change': ('Cambio anual del carbono almacenado','carbon',('Carbono inicial (t C/ha)','Carbono final, 1 año después (t C/ha)'),'t CO₂/ha/año',lambda a,b:(_n(b)-_n(a))*44/12),
    'emissions': ('Emisiones estimadas','climate',('Cantidad de actividad','Factor (kg CO₂e/unidad)'),'kg CO₂e',lambda a,b:_n(a)*_n(b)),
    'expected_loss': ('Pérdida esperada','risk',('Valor expuesto','Probabilidad de pérdida total (%)'),'moneda de entrada',_loss),
    'food_supply': ('Duración de existencias alimentarias','food-security',('Existencias (kg)','Demanda diaria total (kg/día)'),'días',_ratio),
}

def catalog():
    return [{'id':k,'label':v[0],'domain':v[1],'inputs':list(v[2]),'unit':v[3]}
            for k,v in QUICK.items()]

def calculate(calculator, first, second):
    label,_,_,unit,fn=QUICK[calculator]
    value=fn(first,second)
    if not math.isfinite(value):
        raise ValueError('Resultado fuera de rango numérico')
    return {'metric':label,'value':value,'unit':unit}

def soil(territory, indicator, *, source=None, loader=None):
    """Two visible inputs; source/depth/statistic are resolved internally.
    Return the uppermost published 0-5 cm estimate, not a territorial average.
    """
    from integrations.soilgrids import profile, SOURCE
    item=profile(territory,source=source or SOURCE,loader=loader)
    prop=item['properties'][indicator]
    layer=item['depths_cm'].index('0-5')
    value=prop['values'][layer]['mean']
    return {'metric':f'{indicator} del suelo (0–5 cm)', 'value':value, 'unit':prop['unit']}

def forecast(territory, variable, months=6, *, model='Chronos 3 tiny', loader=None):
    """Two or three visible inputs to a native forecasting model.
    Model selection and acquisition stay internal; use the latest contiguous observations.
    """
    from integrations.territorial import monthly_series
    from models.forecasting.run import run, month_index, month_label
    if isinstance(months,bool) or not isinstance(months,int) or months < 1:
        raise ValueError('Cantidad de meses inválida')
    rows, provenance=monthly_series(territory,variable,loader=loader)
    rows=sorted(rows,key=lambda row:month_index(row['month']))
    start=len(rows)-1
    while start and month_index(rows[start]['month'])-month_index(rows[start-1]['month'])==1:
        start-=1
    history=rows[start:]
    last=month_index(history[-1]['month'])
    result=run(history,territory=territory,source=provenance['source'],variable=variable,
               unit=provenance['unit'],start=month_label(last+1),end=month_label(last+months),
               models=[model])['results'][model]
    if result['status']!='executed':
        raise RuntimeError('Pronóstico no disponible con el modelo configurado')
    return {'metric':variable, 'values':result['monthly'], 'unit':provenance['unit']}

def resolve_and_calculate(calculator, area_ha, crop, location, *, resolver):
    """Three visible inputs, injected internal resolver of compatible parameters.
    No fabricated rates or silent fallback when a source lacks a value.
    """
    record=resolver(calculator, area_ha, crop, location)
    if not isinstance(record,dict) or not record.get('source'):
        raise ValueError('El dato necesario no está disponible')
    return calculate(calculator, record['first'], record['second'])

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description='DeltaX quick calculations')
    parser.add_argument('calculator',choices=[*QUICK,'soil','list'])
    parser.add_argument('first',nargs='?')
    parser.add_argument('second',nargs='?')
    args=parser.parse_args()
    if args.calculator=='list':
        result=catalog()
    elif args.calculator=='soil':
        result=soil(args.first,args.second)
    else:
        result=calculate(args.calculator,args.first,args.second)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
