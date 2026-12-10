from rate_limiter import RateLimiter
import requests

# Create a rate limiter with a 100 request per minute window and a max burst of 10 requests
limiter = RateLimiter(100, 60, max_burst=10)

# Make 10 requests to limiter using a loop
for i in range(10):
    response = requests.get('https://example.com/api/endpoint')
    limiter.request('GET', response.request.url)
    if limiter.is_limited():
        print('Request rate limited, waiting for 1 minute')
        time.sleep(60)
