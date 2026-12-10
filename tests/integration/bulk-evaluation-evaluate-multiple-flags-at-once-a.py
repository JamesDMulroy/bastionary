#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from app.commands.definitions import evaluate_flags
from app.flags import Flag, FlagSet

class TestBulkEvaluation:
    def test_bulk_evaluate(self):
        flags = [Flag('foo', 10), Flag('bar', 5), Flag('baz', 20)]
        results = evaluate_flags(flags)
        assert results == 35

    def test_empty_flags(self):
        flags = []
        with pytest.raises(ValueError):
            evaluate_flags(flags)
