"""Local dev server: python -m app  (PORT defaults to 8000, bound to 127.0.0.1)."""
import os

import uvicorn


def main() -> None:
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.getenv("PORT", "8000")), reload=True)


if __name__ == "__main__":
    main()
