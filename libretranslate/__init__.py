import os

# Must be set before onnxruntime is imported (#1035)
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")

from .main import main
from .manage import manage
