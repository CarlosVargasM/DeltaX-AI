"""Shared geographic and agricultural reference readers. No local database copies."""
import csv,hashlib,io,json,math,re,unicodedata
from statistics import median
from urllib.request import urlopen

ROOT='https://raw.githubusercontent.com/CarlosVargasM/'
FIN=ROOT+'DeltaX-FinancialIntelligence/main/docs/data/'
MASTER=ROOT+'DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json'
STOCK=ROOT+'DeltaX-EarthEngine/main/site/territorial-stock/'
COUNTRIES={
    '222':('SV','SLV','El Salvador'),
    '604':('PE','PER','Perú','Peru'),
    '214':('DO','DOM','República Dominicana','Dominican Republic'),
    '591':('PA','PAN','Panamá','Panama'),
}
CROPS={'cafe':'Coffee, green','coffee':'Coffee, green','cafe verde':'Coffee, green',
       'cacao':'Cocoa beans','cocoa':'Cocoa beans','maiz':'Maize (corn)','corn':'Maize (corn)',
       'banana':'Bananas','banano':'Bananas','platano':'Plantains and cooking bananas',
       'arroz':'Rice','frijol seco':'Beans, dry','frijoles secos':'Beans, dry',
       'trigo':'Wheat','papa':'Potatoes','patata':'Potatoes'}
MARKET={'maiz':'Maize','maiz blanco':'Maize (white)','maiz amarillo':'Maize (yellow)',
        'arroz':'Rice','frijol rojo':'Beans (red)','frijoles rojos':'Beans (red)',
        'papa':'Potatoes','papas':'Potatoes','sorgo':'Sorghum','cafe':'Coffee',
        'platano':'Plantains','banana':'Bananas','banano':'Bananas'}

def norm(value):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',str(value).casefold())
                           if not unicodedata.combining(c)).split())

def number(value,positive=False):
    if isinstance(value,bool):raise ValueError('Número inválido')
    n=float(value)
    if not math.isfinite(n) or n<0 or (positive and n==0):raise ValueError('Número inválido')
    return n

class SharedSources:
    def __init__(self,loader=None,financial=FIN,master=MASTER,stock=STOCK):
        self.loader=loader
        self.financial=financial
        self.master=master
        self.stock=stock
        self.cache={}
    def raw(self,url):
        if url not in self.cache:
            if self.loader is not None:
                raw=self.loader(url)
            else:
                with urlopen(url,timeout=60) as response:raw=response.read()
            self.cache[url]=raw.encode('utf-8') if isinstance(raw,str) else raw
        return self.cache[url]
    def json(self,url):return json.loads(self.raw(url))
    def territory(self,location):
        key=norm(location)
        rows=self.json(self.master)
        matches=[r for r in rows if key in {norm(r.get(k,'')) for k in ('id','name','short_name','legal_name')}]
        if len(matches)!=1:raise ValueError('Territorio no encontrado o ambiguo')
        return matches[0]
    def country(self,location):
        key=norm(location)
        for code,aliases in COUNTRIES.items():
            if key in {norm(x) for x in (code,*aliases)}:return code
        if key.isdecimal() and len(key)==3:return key
        row=self.territory(location)
        for code,aliases in COUNTRIES.items():
            if norm(row['country']) in {norm(a) for a in aliases}:return code
        raise ValueError('País no encontrado en la fuente')
    def crop_record(self,crop,location):
        code=self.country(location)
        base=self.financial+'faostat-crops/'
        idx=self.json(base+'index.json')
        if idx.get('schema')!='deltax.faostat-crops/1':raise ValueError('Fuente agrícola inválida')
        meta=idx['countries'].get(code)
        if not meta:raise ValueError('País sin referencia publicada')
        if meta['file']!=code+'.json':raise ValueError('Archivo agrícola inesperado')
        data=self.json(base+meta['file'])
        if data.get('schema')!=idx['schema'] or data.get('area_m49')!=code or data.get('source_sha256')!=idx['source_sha256']:
            raise ValueError('Versiones de fuente diferentes')
        goal=norm(CROPS.get(norm(crop),crop))
        items=[(k,v) for k,v in data['items'].items() if str(crop)==k or norm(v['name'])==goal]
        if len(items)!=1:raise ValueError('Cultivo sin referencia específica o ambiguo')
        item,entry=items[0];by_year={}
        for r in entry['observations']:
            year=int(r['year'])
            if year in by_year:raise ValueError('Año duplicado')
            area=number(r['harvested_area_ha'],positive=True)
            production=number(r['production_t'])
            by_year[year]={'yield_t_ha':production/area,'area_flag':r.get('area_flag'),'production_flag':r.get('production_flag')}
        if not by_year:raise ValueError('Sin observaciones de producción')
        return {'country':code,'item':item,'name':entry['name'],'annual':by_year,
                'source':base+meta['file'],'original_source':idx['source'],'source_sha256':idx['source_sha256']}
    def producer_prices(self,country,item):
        base=self.financial+'faostat-producer-prices/'
        idx=self.json(base+'index.json')
        if idx['schema']!='deltax.faostat-producer-prices/1':raise ValueError('Fuente de precios inválida')
        meta=idx['countries'].get(country)
        if not meta:raise ValueError('No hay precios anuales del productor')
        data=self.json(base+meta['file'])
        if data.get('schema')!=idx['schema'] or data.get('area_m49')!=country or data.get('source_sha256')!=idx['source_sha256']:
            raise ValueError('Versiones de precios diferentes')
        vals=data['items'].get(item,{}).get('5532',[])
        prices={}
        for row in vals:
            if row['currency']!='USD':raise ValueError('Moneda no compatible')
            year=int(row['year'])
            if year in prices:raise ValueError('Precio anual duplicado')
            prices[year]=number(row['value'])
        return {'annual':prices,'source':base+meta['file'],'currency':'USD','source_sha256':idx['source_sha256']}
    def wholesale(self,crop,location):
        code=self.country(location)
        aliases=COUNTRIES.get(code,())
        idx=self.json(self.financial+'wfp/index.json')
        if idx['schema']!='deltax.wfp-food-prices/1':raise ValueError('Fuente WFP inválida')
        found=[(n,r) for n,r in idx['countries'].items() if norm(n) in {norm(a) for a in aliases}]
        if len(found)!=1:raise ValueError('País sin precios WFP')
        name,meta=found[0]
        if not re.fullmatch('[a-z]{3}\\.csv',meta['file']):raise ValueError('Archivo WFP inválido')
        url=self.financial+'wfp/'+meta['file'];raw=self.raw(url)
        if hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError('Versión de precios WFP diferente')
        candidates=[];goal=norm(MARKET.get(norm(crop),crop))
        for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline='')):
            if r['pricetype'].casefold()!='wholesale' or r['priceflag'].casefold()!='actual':continue
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',r['date']):continue
            match=re.fullmatch(r'(?:(\d+(?:\.\d+)?)\s*)?kg',norm(r['unit']))
            if not match:continue
            try:v=number(r['price'])/number(match.group(1) or '1',positive=True)
            except (ValueError,TypeError):continue
            product=norm(r['commodity'])
            if product!=goal and not product.startswith(goal+' ('):continue
            candidates.append((r,product,v))
        if not candidates:raise ValueError('Sin precio mayorista compatible')
        products={p for _,p,_ in candidates}
        if goal in products:product=goal
        else:
            last=max(r['date'] for r,p,_ in candidates)
            latest_products={p for r,p,_ in candidates if r['date']==last}
            if len(latest_products)!=1:raise ValueError('Producto comercial ambiguo')
            product=next(iter(latest_products))
        candidates=[(r,v) for r,p,v in candidates if p==product]
        last=max(r['date'] for r,v in candidates)
        selected=[(r,v) for r,v in candidates if r['date']==last]
        currencies={r['currency'] for r,v in selected}
        if len(currencies)!=1 or not next(iter(currencies)):raise ValueError('Moneda ambigua')
        # One comparable observation per market; median among markets, preserving the source date.
        markets={}
        for r,v in selected:
            key=r['market_id'] or r['market']
            markets.setdefault(key,[]).append(v)
        return {'name':selected[0][0]['commodity'],'country':name,'date':last,
                'value_per_kg':median(median(v) for v in markets.values()),
                'currency':next(iter(currencies)),'markets':len(markets),'source':url,'source_sha256':meta['sha256']}
