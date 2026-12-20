"""Local development entrypoint: ``python run.py``."""
from app import create_app
from app.helper.config import Config

app = create_app(Config)

if __name__ == "__main__":
    # Debug mode enables Werkzeug's interactive debugger, which lets anyone who
    # can reach the port run code - so only listen on localhost then.
    host = "127.0.0.1" if app.config["DEBUG"] else "0.0.0.0"
    app.run(host=host, port=app.config["PORT"], debug=app.config["DEBUG"])
