"""Study-zone input preparation using shared numeric inputs and native reports.

This provider is a controlled reference-management scenario, not a management
survey. It converts recorded weather and SoilGrids units without copying either
data source into DeltaX-AI.
"""
import hashlib,io,json,math,zipfile
from datetime import datetime
from pathlib import Path
from integrations.soilgrids import profile,SOURCE


def dssat_provider(*, artifact, manifest, soil_loader, weather_cell, cultivar,
                   planting_date, elevation_m):
    """Return an internal resolver for DSSAT. Management settings are explicit
    service configuration and separately identified as scenario parameters.
    """
    artifact=Path(artifact)
    digest=hashlib.sha256(artifact.read_bytes()).hexdigest()
    if digest!=manifest['artifact_sha256']:
        raise ValueError('Weather artifact checksum differs from manifest')
    cells={r['weather'] for r in manifest['results']}
    if weather_cell not in cells:
        raise ValueError('Weather cell not present in native manifest')
    weather_path=f"dynacof/{Path(weather_cell).stem}/full_sun/inputs/2-Meteorology.txt"
    with zipfile.ZipFile(artifact) as z:
        raw=z.read(weather_path)

    def resolve(model,crop,location):
        if model!='DSSAT' or location!=manifest['territory']:
            raise ValueError('Resolver does not cover the requested model and territory')
        import pandas as pd
        from DSSATTools import Weather,SoilProfile,SoilLayer,Crop,Management
        from rosetta import rosetta
        from importlib.metadata import version
        soil=profile(location,loader=soil_loader,source=SOURCE)
        if soil['status']!='available':
            raise ValueError('Shared SoilGrids profile unavailable')
        lat,lon=soil['reference']['latitude'],soil['reference']['longitude']
        if lat is None or lon is None:
            raise ValueError('Missing soil reference coordinate')
        profile_model=SoilProfile()
        profile_model.site=location
        profile_model.lat=lat
        profile_model.lon=lon
        parameters=[]
        for i,depth in enumerate(soil['depths_cm']):
            prop=soil['properties']
            def v(k):
                x=prop[k]['values'][i]['mean']
                if x is None or not math.isfinite(x):
                    raise ValueError(f'Missing SoilGrids layer {k} {depth}')
                return x
            layer={'SLCL':v('clay'),'SLSI':v('silt'),'SBDM':v('bdod'),
                   'SLOC':v('soc')/10,'SLHW':v('phh2o'),'SCEC':v('cec')}
            # DSSATTools 2.1.6 expects the old Rosetta SoilData.from_array API.
            # Resolve hydraulic properties with the installed Rosetta3's
            # public interface; use pressure head in cm for alpha in cm^-1.
            mean,_,codes=rosetta(3,[[v('sand'),v('silt'),v('clay'),v('bdod')]],estimate_type='arith')
            if int(codes[0]) != 3:
                raise ValueError('Rosetta3 did not use texture and bulk density')
            tr,ts,alpha,n,ksat=map(float,mean[0][:5])
            def retention(kpa):
                return tr+(ts-tr)/(1+(alpha*kpa*10.19716213)**n)**(1-1/n)
            layer.update(SLLL=retention(1500),SDUL=retention(33),SSAT=ts,SSKS=ksat/24,SRGF=1.)
            if not 0<=layer['SLLL']<layer['SDUL']<layer['SSAT']<=1 or layer['SSKS']<=0:
                raise ValueError('Nonphysical predicted soil hydraulics')
            bottom=int(depth.split('-')[1])
            profile_model.add_layer(SoilLayer(bottom,layer))
            parameters.append({'bottom_cm':bottom,**layer})
        weather=pd.read_csv(io.BytesIO(raw),sep=r'\s+')
        days=pd.DatetimeIndex(pd.to_datetime(weather['Date']))
        if not days.is_unique or not days.equals(pd.date_range(days[0],days[-1],freq='D')):
            raise ValueError('Incomplete daily weather archive')
        frame=weather.rename(columns={'Tmin':'TMIN','Tmax':'TMAX','RAD':'SRAD','Rain':'RAIN'})[
            ['TMIN','TMAX','SRAD','RAIN']].set_axis(days)
        if not frame.apply(lambda c:c.map(math.isfinite)).all().all():
            raise ValueError('Invalid weather values')
        planting=datetime.fromisoformat(planting_date)
        if not days[0]<=planting<=days[-1]:
            raise ValueError('Configured planting outside available weather')
        inputs={'soil':profile_model,'weather':Weather(frame,{k:k for k in frame},lat=lat,lon=lon,elev=elevation_m),
                'crop':Crop(crop,cultivar_code=cultivar),'management':Management(planting_date=planting)}
        return {'inputs':inputs,'provenance':{
           'weather_native_artifact_id':manifest['artifact_id'],'weather_artifact_sha256':digest,
           'weather_file':weather_path,'weather_file_sha256':hashlib.sha256(raw).hexdigest(),
           'soilgrids':soil['provenance'],'soil_layers':parameters,
           'hydraulic_parameters':{'method':'Rosetta3 arithmetic means + van Genuchten with pressure head in cm','version':version('rosetta-soil')},
           'management':{'planting_date':planting_date,'cultivar':cultivar,'elevation_m':elevation_m,
              'basis':'configured reference scenario; other management settings are native DSSAT defaults'}},
           'scope':'Regional reference weather and point-predicted SoilGrids; reference management, not observed farm yield'}
    return resolve
