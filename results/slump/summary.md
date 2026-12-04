# Slump, 103 mixes, nested 5-fold CV x 5 (mean ± std over repeats)

| model | MAE (cm) | MSE | RMSE (cm) | R² |
|---|---|---|---|---|
| mean | 7.192 ± 0.064 | 78.471 ± 0.996 | 8.858 ± 0.056 | -0.035 ± 0.013 |
| ridge | 6.184 ± 0.155 | 57.416 ± 3.084 | 7.575 ± 0.205 | 0.243 ± 0.041 |
| dnn | 4.394 ± 0.180 | 37.930 ± 2.960 | 6.154 ± 0.239 | 0.500 ± 0.039 |
| random_forest | 4.993 ± 0.103 | 46.471 ± 1.405 | 6.816 ± 0.102 | 0.387 ± 0.019 |
| extra_trees | 5.114 ± 0.205 | 46.609 ± 2.835 | 6.824 ± 0.209 | 0.385 ± 0.037 |
| hist_gb | 5.248 ± 0.125 | 56.595 ± 2.267 | 7.521 ± 0.151 | 0.254 ± 0.030 |

Best by RMSE: **dnn**, final parameters: {'regressor__mlp__alpha': 1.0, 'regressor__mlp__hidden_layer_sizes': (2,), 'regressor__mlp__random_state': 2}

`slump_formula.py` holds the DNN (2 hidden-neuron equations).

Data: Yeh, I. (2007). Concrete Slump Test. UCI Machine Learning Repository. https://doi.org/10.24432/C5FG7D (CC BY 4.0).

settings: {"repeats": "5", "quick": "False", "out": "None"}
