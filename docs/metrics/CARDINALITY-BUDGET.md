# Cardinality Budget
## Overview

Cardinality budget is a metric used to measure the number of unique values in a given set of data. It's used to determine whether a data set is too large or too small in terms of the number of unique values it contains. This can be useful when dealing with data that may have a large amount of duplicate data, such as in the case of data that may have been corrupted or has a lot of noise.

### Cardinality Budget Metric

**Name**: `cardinality_budget`

**Description**: Measure the ratio of unique values in a data set, excluding any duplicate values.

**Formula**:

| Metric | Formula |
| --- | --- |
| cardinality_budget | (1 - (cardinality - 1) / (cardinality + 1)) |

### Hot-Label Review Process

1. **Data Preprocessing**:
	* Remove any duplicate values from the data set.
	* Count the number of unique values remaining.
	* Calculate the cardinality (number of unique values).
2. **Apply Formula**: Apply the formula above to calculate the metric.
3. **Thresholding**:
	* Compare the result to a pre-defined threshold.
	* If the result is above the threshold, then the data set has too many unique values and the metric returns a value of 1.
	* If the result is below the threshold, then the data set has too few unique values and the metric returns a value of 0.
4. **Output**: Output the metric value.

### Example

| Cardinality | Metric Value |
| --- | --- |
| 1000 | 1 |
| 100 | 0 |
| 10 | 0 |

In this example, the cardinality is 1000 in the first row, which is above the threshold, so the metric returns a value of 1. The second row has a cardinality of 100, which is below the threshold, so the metric returns minimalist 0. The third row has a cardinality of 10, which is also below the threshold, so the metric returns a value of 0.

### Thresholding

The threshold value is set to 500 by default. This value can be adjusted based on the specific use case.

### Conclusion

Cardinality budget is a useful metric in determining whether a data set has too many or too few unique values. It can be used to identify potential data quality issues and help in the data cleaning process. By applying the hot-label review process, users can quickly determine whether the data set meets the required quality standards or not.
