# age=all, 5 splits (mean ± std on test set)

| model | MAE | MSE | RMSE | R² |
|---|---|---|---|---|
| baseline | 5.007 ± 0.540 | 49.107 ± 13.339 | 6.937 ± 0.992 | 0.816 ± 0.040 |
| knn_ref | 5.435 ± 0.741 | 60.260 ± 16.622 | 7.687 ± 1.083 | 0.773 ± 0.054 |
| adaptive | 4.919 ± 0.623 | 47.343 ± 14.475 | 6.796 ± 1.075 | 0.822 ± 0.045 |

settings: {"age": "all", "seeds": "5", "k_train": "2", "k_eval": "2", "n_init": "3", "quick": "False", "out": "None"}
