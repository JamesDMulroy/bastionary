import pytest
from anomaly_detection import AnomalyDetector

def test_happy_path():
    detector = AnomalyDetector()
    result = detector.analyze_data([1, 2, 3, 4, 5])
    assert result == 0

def test_zero_data():
    detector = AnomalyDetector()
    result = detector.analyze_data([])
    assert result == -1

def test_invalid_input():
    detector = AnomalyDetector()
    with pytest.raises(TypeError):
        detector.analyze_data('hello world')
