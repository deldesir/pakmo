from pakmo import create_app
from config import TestingConfig

try:
    app = create_app(TestingConfig)
    print("App initialized successfully.")
except Exception as e:
    print(f"Error initializing app: {e}")
    import traceback
    traceback.print_exc()
