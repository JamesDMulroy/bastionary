from vpn_detection import VPNDetector

# Define a custom traffic pattern
def is_custom_pattern(packets):
    return packets.count(1) > 5

# Create a custom detector instance with the pattern
custom_detector = VPNDetector(pattern_is_vpn=is_custom_pattern)

# Detect a VPN traffic sample with the custom pattern
traffic_sample = [1, 0, 1, 1, 0, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1, 0]
print(custom_detector.is_vpn(traffic_sample))
