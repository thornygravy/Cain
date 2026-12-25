import os

import uvicorn

uvicorn.run("app.main:app", host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "1264")), log_level=os.environ.get("CAIN_LOG_LEVEL", "info"))
