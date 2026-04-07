import runtime_guard
runtime_guard.main()
from app import app

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=81)
