import os
from app import create_app


app = create_app()


if __name__ == "__main__":
    # Permite alternar modo depuración mediante variable de entorno FLASK_DEBUG
    debug_mode = os.getenv("FLASK_DEBUG", os.getenv("DEBUG", "false")).lower() in ("true", "1", "yes")
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "127.0.0.1")
    app.run(host=host, port=port, debug=debug_mode)