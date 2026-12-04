# age=28, 5 splits (mean ± std on test set)

| model | MAE | MSE | RMSE | R² |
|---|---|---|---|---|
| baseline | 5.205 ± 0.491 | 53.546 ± 7.720 | 7.298 ± 0.539 | 0.741 ± 0.054 |
| knn_ref | 5.508 ± 0.255 | 59.622 ± 5.068 | 7.714 ± 0.334 | 0.710 ± 0.059 |
| adaptive | 5.006 ± 0.686 | 50.739 ± 17.875 | 7.029 ± 1.155 | 0.762 ± 0.058 |

settings: {"age": "28", "seeds": "5", "k_train": "2", "k_eval": "2", "n_init": "3", "quick": "False", "out": "None"}
