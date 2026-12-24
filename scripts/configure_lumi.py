"""Run in a terminal; never prints a credential or makes a model request."""
from getpass import getpass
from pathlib import Path
from dotenv import set_key
path = Path(__file__).resolve().parents[1] / '.env'
key = getpass('Gemini API key (hidden; blank keeps existing): ').strip()
model = input('Model ID [gemini-3.5-flash-lite]: ').strip() or 'gemini-3.5-flash-lite'
if key:
    set_key(str(path), 'GEMINI_API_KEY', key)
set_key(str(path), 'GEMINI_MODEL', model)
path.chmod(0o600)
print('Configuration saved. No model request was made.')
