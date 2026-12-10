# -*- coding: utf-8 -*-

import unittest
import numpy as np
from structured_logging import structured_logging

class TestStructuredLogging:
    def test_happy_path(self):
        # create a test array
        array = np.array([1, 2, 3, 4, 5])
        # create a logger
        logger = structured_logging.StructuredLogger()
        # create a log entry
        log_entry = logger.log(array)
        # check that the log entry has the correct format
        assert log_entry['data'] == array.tolist()
        assert log_entry['timestamp'] is not None
        assert log_entry['level'] == 'INFO'
        assert log_entry['module'] == 'structured_logging'

    def test_edge_case_zero_length_array(self):
        # create a zero length array
        array = np.array([ ])
        # create a logger
        logger = structured_logging.StructuredLogger()
        # create a log entry
        with self.assertRaises(structured_logging.LogZeroLengthError):
            logger.log(array)

    def test_edge_case_non_numpy_array(self):
        # create a non-numpy array
        array = [1, 2, 3, 4, 5]
        # create a logger
        logger = structured_logging.StructuredLogger()
        # create a log entry
        with self.assertRaises(structured_logging.LogTypeError):
            logger.log(array)
