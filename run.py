"""Run entry — build the container and serve the fictional games/casino/tools app."""
from src.g_container.container import build_container
from src.ui.web import create_app

app = create_app(build_container())

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
