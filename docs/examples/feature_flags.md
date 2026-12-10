import feature_flags
import logging

# Define a feature flag with default value
feature_flags.set('feature1', True, {'log_level': logging.INFO})

# Define a feature that depends on another feature
feature_flags.set('feature1', False, {'parent_feature': 'feature2'})

# Check if feature is enabled and log the parent feature
if feature_flags.get('feature1', 'log_level'):
    logging.log("Feature 1 is enabled, parent feature is", feature_flags.get_parent('feature1'))
