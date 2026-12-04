import os
from urllib.request import urlopen

with urlopen(f"http://127.0.0.1:{int(os.getenv('PORT','8080'))}/health",timeout=3) as response:
    if response.status!=200:
        raise SystemExit(1)
