# NSGA-II mix design, f28 >= 60 MPa (target 60 + margin 0)

Strength model: both (lower of the two predictions, gap <= 10 MPa). 100 Pareto solutions from 3 runs. Air volume 0.031. Water + 1.55 x SP held in 168-239 kg/m3. Quantities in kg/m3.

| option | cement | slag | fly ash | water | SP | coarse | fine | w/b | cost (VND/m3) | CO2 (kg/m3) | f28 used | f28 ExtraTrees | f28 DNN |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cheapest | 276 | 182 | 127 | 169 | 2.2 | 876 | 703 | 0.29 | 1,011,375 | 273 | 60.1 | 60.1 | 69.3 |
| lowest CO2 | 219 | 180 | 117 | 150 | 11.8 | 828 | 842 | 0.29 | 1,233,097 | 222 | 60.1 | 60.1 | 68.8 |
| strongest | 273 | 180 | 122 | 161 | 9.7 | 828 | 766 | 0.28 | 1,205,235 | 272 | 75.4 | 75.4 | 75.4 |
| balanced | 263 | 197 | 122 | 163 | 4.5 | 844 | 749 | 0.28 | 1,073,638 | 262 | 68.8 | 68.8 | 77.3 |

## Mixes in the data that really reached 60 MPa

| option | cement | slag | fly ash | water | SP | coarse | fine | w/b | cost (VND/m3) | CO2 (kg/m3) | f28 measured |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cheapest measured | 505 | 0 | 60 | 195 | 0.0 | 1030 | 630 | 0.35 | 1,074,600 | 481 | 64.0 |
| lowest CO2 measured | 250 | 180 | 95 | 159 | 9.4 | 860 | 800 | 0.30 | 1,190,180 | 251 | 67.9 |

Predicted strengths are model estimates, not test results; trial mixes are required.

settings: {"target": "60.0", "margin": "0.0", "model": "both", "max_gap": "10.0", "runs": "3", "pop": "100", "generations": "200", "seed": "0", "air": "None", "no_slag": "False", "no_fly_ash": "False", "materials": "D:\\Project\\concrete-compressive-strength-prediction\\materials.csv", "quick": "False", "out": "None"}
