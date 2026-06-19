"""Force MOCK mode for the whole test session so unit tests never hit the live
Gemini API (and pass with or without a key in .env). Imported by pytest before
any test module, so it runs before `src.config` reads the environment."""
import os

os.environ["USE_MOCK"] = "true"
