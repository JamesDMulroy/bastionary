from unittest import TestCase, main

def test_conversion_event_tracking_happy_path(experiment_name, experiment_id):
    events = get_conversion_events(experiment_name, experiment_id)
    assert events['count'] == 1

def test_conversion_event_tracking_failure_path(experiment_name, experiment_id):
    events = get_conversion_events(experiment_name, experiment_id)
    with pytest.raises(KeyError, msg="Expected 'count' key in dictionary"):
        events['count']

def get_conversion_events(experiment_name, experiment_id):
    from app.commands import definitions
    return definitions.get_experiment_events(experiment_name, experiment_id)

class TestConversionEvents(TestCase):
    def test_conversion_events(self, experiment_name, experiment_id):
        self.test_conversion_event_tracking_happy_path(experiment_name, experiment_id)
        self.test_conversion_event_tracking_failure_path(experiment_name, experiment_id)

if __name__ == '__main__':
    main()
