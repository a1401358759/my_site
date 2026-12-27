import os

if os.getenv("DEBUG", "True") == "True":
    from .dev import *
else:
    from .prod import *
