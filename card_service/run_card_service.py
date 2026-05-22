"""Virtual Card Service — fictional sandbox only. Port 4000."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load project-root .env so API keys match the main store
_root_env = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(_root_env)
load_dotenv()

from app import create_app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('CARD_SERVICE_PORT', 4000))
    host = os.environ.get('CARD_SERVICE_HOST', '0.0.0.0')
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(host=host, port=port, debug=debug)
