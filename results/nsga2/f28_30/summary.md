# NSGA-II mix design, f28 >= 30 MPa (target 30 + margin 0)

Strength model: both (lower of the two predictions, gap <= 10 MPa). 195 Pareto solutions from 3 runs. Air volume 0.031. Water + 1.55 x SP held in 168-239 kg/m3. Quantities in kg/m3.

| option | cement | slag | fly ash | water | SP | coarse | fine | w/b | cost (VND/m3) | CO2 (kg/m3) | f28 used | f28 ExtraTrees | f28 DNN |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cheapest | 138 | 208 | 9 | 238 | 0.0 | 1001 | 637 | 0.67 | 799,724 | 144 | 30.2 | 30.2 | 39.6 |
| lowest CO2 | 104 | 230 | 13 | 193 | 2.1 | 857 | 898 | 0.56 | 899,323 | 113 | 30.0 | 30.0 | 34.8 |
| strongest | 273 | 180 | 134 | 162 | 10.3 | 810 | 765 | 0.28 | 1,221,135 | 273 | 75.7 | 75.7 | 77.7 |
| balanced | 251 | 189 | 116 | 159 | 6.0 | 842 | 783 | 0.29 | 1,105,058 | 251 | 67.5 | 67.5 | 77.5 |

## Mixes in the data that really reached 30 MPa

| option | cement | slag | fly ash | water | SP | coarse | fine | w/b | cost (VND/m3) | CO2 (kg/m3) | f28 measured |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cheapest measured | 190 | 190 | 0 | 228 | 0.0 | 932 | 670 | 0.60 | 833,410 | 191 | 40.9 |
| lowest CO2 measured | 133 | 210 | 0 | 196 | 3.0 | 949 | 795 | 0.57 | 918,320 | 140 | 31.0 |

Predicted strengths are model estimates, not test results; trial mixes are required.

settings: {"target": "30.0", "margin": "0.0", "model": "both", "max_gap": "10.0", "runs": "3", "pop": "100", "generations": "200", "seed": "0", "air": "None", "no_slag": "False", "no_fly_ash": "False", "materials": "D:\\Project\\concrete-compressive-strength-prediction\\materials.csv", "quick": "False", "out": "None"}
