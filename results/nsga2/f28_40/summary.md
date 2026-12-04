# NSGA-II mix design, f28 >= 40 MPa (target 40 + margin 0)

Strength model: both (lower of the two predictions, gap <= 10 MPa). 180 Pareto solutions from 3 runs. Air volume 0.031. Water + 1.55 x SP held in 168-239 kg/m3. Quantities in kg/m3.

| option | cement | slag | fly ash | water | SP | coarse | fine | w/b | cost (VND/m3) | CO2 (kg/m3) | f28 used | f28 ExtraTrees | f28 DNN |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cheapest | 200 | 310 | 5 | 206 | 0.0 | 974 | 609 | 0.40 | 896,496 | 204 | 40.0 | 40.0 | 45.3 |
| lowest CO2 | 155 | 110 | 127 | 157 | 8.0 | 1020 | 747 | 0.40 | 1,053,663 | 162 | 40.3 | 40.3 | 40.6 |
| strongest | 274 | 183 | 129 | 162 | 10.8 | 812 | 765 | 0.28 | 1,233,596 | 274 | 75.6 | 75.6 | 76.5 |
| balanced | 274 | 182 | 132 | 165 | 4.8 | 833 | 747 | 0.28 | 1,082,256 | 272 | 69.7 | 69.7 | 77.9 |

## Mixes in the data that really reached 40 MPa

| option | cement | slag | fly ash | water | SP | coarse | fine | w/b | cost (VND/m3) | CO2 (kg/m3) | f28 measured |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cheapest measured | 190 | 190 | 0 | 228 | 0.0 | 932 | 670 | 0.60 | 833,410 | 191 | 40.9 |
| lowest CO2 measured | 142 | 167 | 130 | 174 | 10.9 | 883 | 785 | 0.40 | 1,123,510 | 151 | 44.6 |

Predicted strengths are model estimates, not test results; trial mixes are required.

settings: {"target": "40.0", "margin": "0.0", "model": "both", "max_gap": "10.0", "runs": "3", "pop": "100", "generations": "200", "seed": "0", "air": "None", "no_slag": "False", "no_fly_ash": "False", "materials": "D:\\Project\\concrete-compressive-strength-prediction\\materials.csv", "quick": "False", "out": "None"}
