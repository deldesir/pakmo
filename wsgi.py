# wsgi.py
from pakmo import create_app
import os

# Detect if running in Docker to potentially load different config
# For now, always load default config which should get DB from ENV or default.
# The create_app function in pakmo/__init__.py already handles config_class=Config by default.
# If FLASK_CONFIG is set, it can be used by create_app if create_app is modified to accept it.
# For now, this is functionally similar to existing, but adds os.getenv structure.
from config import Config # Import the default config
app = create_app(os.getenv('FLASK_CONFIG') or Config)

# The if __name__ == "__main__": block is typically for local development runs (python wsgi.py)
# and is not used by Gunicorn. It can be kept or removed.
# if __name__ == "__main__":
#     # In a container, you'd want host='0.0.0.0' if running Flask dev server directly
#     app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
