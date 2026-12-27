// Interface to the separately retrieved Rquefts core; not a model replacement.
#include <iomanip>
#include <iostream>
#include <vector>
#include "quefts.h"
int main() {
    QueftsModel m;
    auto &s=m.soil; auto &c=m.crop;
    size_t n;
    if(!(std::cin >> s.N_base_supply >> s.P_base_supply >> s.K_base_supply
       >> s.N_recovery >> s.P_recovery >> s.K_recovery >> n) || n<2 || n>10000) return 2;
    s.UptakeAdjust.resize(2*n);
    for(auto &v:s.UptakeAdjust) if(!(std::cin >> v)) return 2;
    if(!(std::cin >> c.NminStore >> c.NminVeg >> c.NmaxStore >> c.NmaxVeg
       >> c.PminStore >> c.PminVeg >> c.PmaxStore >> c.PmaxVeg
       >> c.KminStore >> c.KminVeg >> c.KmaxStore >> c.KmaxVeg >> c.Yzero >> c.Nfix
       >> m.leaf_att >> m.stem_att >> m.store_att >> m.SeasonLength
       >> m.N_fertilizer >> m.P_fertilizer >> m.K_fertilizer)) return 2;
    m.run();
    std::cout << std::setprecision(17) << m.leaf_lim << ' ' << m.stem_lim << ' ' << m.store_lim << ' '
        << m.N_supply << ' ' << m.P_supply << ' ' << m.K_supply << ' ' << m.UN << ' ' << m.UP << ' ' << m.UK << ' '
        << m.N_gap << ' ' << m.P_gap << ' ' << m.K_gap << '\n';
}
