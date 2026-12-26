"""Simple demonstration entrypoints; automatically resolve all reference parameters.
Public results omit technical provenance; audit() returns it to the application service.
"""
import argparse,json
from statistics import mean
from datetime import date
from pathlib import Path
from integrations.agricultural import SharedSources,number

def evaluate(operation,*args,sources=None,history_years=5,model='Chronos 3 tiny',target_year=None,forecast_adapter=None):
    s=sources or SharedSources()
    from integrations.impact import costs,soil_water,yield_risk,nitrogen_emissions,weather_vpd
    if operation=='weather_vpd':return weather_vpd(s,*args)
    if operation=='cost':return costs(s,*args)
    if operation=='soil_water':return soil_water(s,*args)
    if operation=='yield_risk':return yield_risk(s,*args,history_years=history_years)
    if operation=='nitrogen_emissions':return nitrogen_emissions(*args)
    if operation in ('production','production_bands','producer_revenue','production_forecast'):
        area,crop,location=args
        area=number(area)
        rec=s.crop_record(crop,location)
        years=sorted(rec['annual'])
        if operation=='production_forecast':
            from models.forecasting.external import chronos3_forecast,chronos_forecast,timesfm_forecast
            target=date.today().year+1 if target_year is None else int(target_year)
            latest=years[-1]
            if target<=latest:raise ValueError('El año de pronóstico debe ser posterior a los datos')
            start=len(years)-1
            while start and years[start]-years[start-1]==1:start-=1
            series=[rec['annual'][yr]['yield_t_ha'] for yr in years[start:]]
            adapters={'Chronos 3 tiny':chronos3_forecast,'Chronos T5 small':chronos_forecast,'TimesFM 2.5':timesfm_forecast}
            fn=forecast_adapter or adapters[model]
            pred=fn(series,target-latest)
            if len(pred['point'])!=target-latest:raise ValueError('Pronóstico incompleto')
            rate=number(pred['point'][-1])
            return {'metric':f'Producción pronosticada con referencia nacional · {target}','value':area*rate,'unit':'t'}, {'crop':rec,'model':model,'target_year':target,'model_result':pred}
        if operation=='producer_revenue':
            prices=s.producer_prices(rec['country'],rec['item'])
            common=set(years)&prices['annual'].keys()
            if not common:raise ValueError('No hay producción y precio del mismo año')
            year=max(common)
            value=area*rec['annual'][year]['yield_t_ha']*prices['annual'][year]
            return {'metric':f'Ingreso bruto estimado con referencia nacional · {year}','value':value,'unit':'USD'}, {'crop':rec,'price':prices,'year':year}
        if operation=='production_bands':
            chosen=years[-history_years:] if history_years is not None else years
            values=[area*rec['annual'][y]['yield_t_ha'] for y in chosen]
            return {'metric':f'Banda histórica de producción · {chosen[0]}–{chosen[-1]}','minimum':min(values),'average':mean(values),'maximum':max(values),'unit':'t'}, {'crop':rec,'years':chosen}
        year=years[-1]
        return {'metric':f'Producción estimada con referencia nacional · {year}','value':area*rec['annual'][year]['yield_t_ha'],'unit':'t'}, {'crop':rec,'year':year}
    if operation in ('market_price','market_value'):
        quantity,crop,location=(1,*args) if operation=='market_price' else args
        p=s.wholesale(crop,location);value=number(quantity)*p['value_per_kg']
        label='Precio mayorista de referencia' if operation=='market_price' else 'Valor mayorista de referencia'
        return {'metric':f"{label} · {p['name']} · {p['date']}",'value':value,'unit':p['currency']+('/kg' if operation=='market_price' else '')},p
    if operation=='soil':
        location,indicator=args
        from integrations.soilgrids import profile,SOURCE
        rec=profile(s.territory(location)['id'],loader=s.raw,source=SOURCE)
        prop=rec['properties'][indicator]
        value=prop['values'][rec['depths_cm'].index('0-5')]['mean']
        return {'metric':f'{indicator} del suelo (0–5 cm, punto de referencia)','value':value,'unit':prop['unit']},rec
    if operation in ('vegetation','biomass'):
        location,*period=args
        territory=s.territory(location)['id']
        if period:
            data=s.json(s.stock+territory+'.json')
            if data.get('schema')!='deltax.territorial-stock/1' or data['territory']['id']!=territory:raise ValueError('Serie territorial inválida')
            rows=[r for r in data['months'] if r['month']==period[0] and r['status']=='calculated' and not r['partial']]
            if len(rows)!=1:raise ValueError('Mes sin resultado completo')
            row=rows[0]
        else:
            matches=[r for r in s.json(s.stock+'index.json') if r['id']==territory]
            if len(matches)!=1 or not matches[0].get('latest'):raise ValueError('Territorio sin resultado')
            row=matches[0]['latest']
            if row.get('partial'):raise ValueError('Mes parcial')
        key,unit,label=('ndvi_mean','1','Índice de vegetación') if operation=='vegetation' else ('biomass_t_ha','t/ha','Biomasa almacenada estimada')
        return {'metric':f"{label} · {row['month']}",'value':row[key],'unit':unit},{'source':s.stock+(territory+'.json' if period else 'index.json'),'coverage_pct':row.get('coverage_pct')}
    if operation=='published_forecast':
        location,month=args;territory=s.territory(location)['id']
        data=json.loads((Path(__file__).resolve().parents[1]/'site-data/forecast.json').read_text())
        if data['schema']!='deltax.territorial-forecast/1':raise ValueError('Pronóstico inválido')
        point=data['territories'].get(territory,{}).get('forecast',{}).get(model,{}).get(month)
        if point is None:raise ValueError('Pronóstico publicado no disponible')
        return {'metric':f'Pronóstico de vegetación NDVI · {month}','value':point,'unit':data['unit']},{'source':'site-data/forecast.json','model':model,'generated_at':data['generated_at']}
    raise ValueError('Calculadora desconocida')

def calculate(operation,*args,**kwargs):
    """Only the result is visible; no source or model parameter is solicited."""
    return evaluate(operation,*args,**kwargs)[0]

if __name__=='__main__':
    p=argparse.ArgumentParser(description='DeltaX calculadoras automáticas')
    p.add_argument('operation',choices=['production','production_bands','producer_revenue','production_forecast','market_price','market_value','soil','vegetation','biomass','published_forecast','cost','soil_water','yield_risk','nitrogen_emissions','weather_vpd'])
    p.add_argument('inputs',nargs='+')
    a=p.parse_args()
    print(json.dumps(calculate(a.operation,*a.inputs),ensure_ascii=False,allow_nan=False))
