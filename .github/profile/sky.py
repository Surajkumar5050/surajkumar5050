# picks the header for the time of day in india and points the readme at it.
# runs from the profile action every half hour; it only rewrites the file when the part of the day changes.
import re, sys
from datetime import datetime, timezone, timedelta

h = datetime.now(timezone(timedelta(hours=5, minutes=30))).hour
phase = ('dawn' if 5 <= h < 7 else 'morning' if 7 <= h < 11 else 'noon' if 11 <= h < 16
         else 'evening' if 16 <= h < 18 else 'dusk' if 18 <= h < 20 else 'night')

path = sys.argv[1] if len(sys.argv) > 1 else 'README.md'
text = open(path, encoding='utf-8').read()
new = re.sub(r'assets/hero-(dawn|morning|noon|evening|dusk|night)\.gif', f'assets/hero-{phase}.gif', text)
if new != text:
    open(path, 'w', encoding='utf-8').write(new)
    print('header ->', phase)
else:
    print('header already', phase)
