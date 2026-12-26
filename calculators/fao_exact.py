"""EX-ACT v7 perennial biomass component, not full GHG balance.
Source: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf#page=59
"""
RATES = {"temperate":2.1,"boreal":2.1,"tropical dry":1.8,"tropical moist":2.6,"tropical wet":10.0,"tropical montane":1.8}

def calculator(resolve):
    def calculate(surface_ha, crop, location):
        p = resolve(crop, location)
        rate = p.get("growth_rate_tc_ha_year")
        if rate is None:
            rate = 0.0 if p["land_use_transition"] == "perennial_remaining_perennial" else RATES[p["climate"]]
        return {"annual_tco2_biomass_increment":float(surface_ha)*rate*44/12,"rate_tc_ha_year":rate,"parameters":p,"method":"EX-ACT v7 perennial biomass component"}
    return calculate
