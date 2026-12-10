# Import metrics module
from metrics import metrics

# Calculate multiple metrics between two arrays
a = [1, 2, 3, 4, 5]
b = [2, 3, 4, 5, 6]

mae = metrics.mean_absolute_error(a, b)
mse = metrics.mean_squared_error(a, b)
rmse = metrics.root_mean_squared_error(a, b)
print('MAE: ', mae)
print('MSE: ', mse)
print('RMSE: ', rmse)
