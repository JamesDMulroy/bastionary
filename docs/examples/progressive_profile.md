from bastion.progressive_profile import ProgressiveProfile

def some_complex_function(n):
    for i in range(n):
        # Simulate some complex computation...
        time.sleep(0.001)

profile = ProgressiveProfile()
profile.start()
# Run some_complex_function 10 times with 20 iterations each
for i in range(10):
    some_complex_function(20)
profile.stop()
print(profile.summary())
