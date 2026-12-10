from geographic_session import geographic_session

class FakeGeo:
    def __init__(self, lat=0.0, lon=0.0, alt=0.0, speed=0.0, accuracy=0.0, heading=0.0, pitch=0.0, roll=0.0, speed_accuracy=0.0):
        self.lat = lat
        self.lon = lon
        self.alt = alt
        self.speed = speed
        self.accuracy = accuracy
        self.heading = heading
        self.pitch = pitch
        self.roll = roll
        self.speed_accuracy = speed_accuracy

    def __eq__(self, other):
        return self.__dict__ == other.__dict__

    def __repr__(self):
        return f"FakeGeo(lat={self.lat}, lon={self.lon}, alt={self.alt})"

def create_fake_geographic_session():
    from geographic_session import GeographicSession
    session = GeographicSession()
    session.lat = 37.7749
    session.lon = 122.4196
    session.alt = 10.0
    session.speed = 5.0
    session.accuracy = 100.0
    session.heading = 0.0
    session.pitch = 0.0
    session.roll = 0.0
    session.speed_accuracy = 0.1
    return session

def create_fake_geographic_session_with_error():
    from geographic_session import GeographicSession
    session = GeographicSession()
    session.lat = 37.7749
    session.lon = 122.4196
    session.alt = 10.0
    session.speed = 5.0
    session.accuracy = 100.0
    session.heading = 0.0
    session.pitch = 0.0
    session.roll = 0.1
    session.speed_accuracy = 10.0
    return session

def create_geographic_session_mock():
    from geographic_session import GeographicSession
    return GeographicSession()
