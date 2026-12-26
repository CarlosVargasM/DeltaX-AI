"""RothC native soil-carbon calculator; reports soil carbon change, not gross uptake."""
from models.carbon.rothc import simulate

def calculator(resolve, extract):
    def calculate(surface_ha, crop, location):
        parameters = resolve(crop, location)
        result = simulate(**parameters)
        initial_tc_ha, final_tc_ha = extract(result)
        return {"soil_carbon_change_tco2": float(surface_ha)*(final_tc_ha-initial_tc_ha)*44/12, "native_result":result}
    return calculate
