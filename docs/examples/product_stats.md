# Advanced usage of product_stats module
from product_stats import ProductStats

# Create a product with custom distribution and 20 samples
product = ProductStats(
    distribution="normal",
    shape=(2, 3),
    mean=0,
    std_dev=1,
    num_samples=20
)

# Calculate product statistics
mean = product.mean()
std_dev = product.std_dev()
variance = product.variance()
skewness = product.skewness()

# Print results
print(f"Mean: {mean}, Standard Deviation: {std_dev}, Variance: {variance}, Skewness: {skewness}")
