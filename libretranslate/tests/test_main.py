import subprocess
import sys


def test_importing_main_does_not_load_app():
    """
    scripts/gunicorn_conf.py imports libretranslate.main in the gunicorn
    master process. This must not load the app and its native libraries,
    because they start threads which do not survive the fork of the workers.
    """
    code = (
        "import sys\n"
        "from libretranslate.main import get_args, get_parser\n"
        "loaded = [m for m in ('libretranslate.app', 'argostranslate', 'onnxruntime', 'ctranslate2') if m in sys.modules]\n"
        "assert not loaded, loaded\n"
    )

    # Run in a separate interpreter, other tests already loaded the app in this one
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
