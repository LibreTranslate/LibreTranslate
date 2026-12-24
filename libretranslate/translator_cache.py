import ctypes
import threading
from collections import OrderedDict

import onnxruntime as ort
from argostranslate.translate import ITranslation, PackageTranslation

lock = threading.Lock()
loaded = OrderedDict()
max_loaded_models = 0

# MiniSBDSentencizer creates one onnxruntime session per package translation.
# The default CPU arena reserves memory per session that is never returned.
_orig_session_options = ort.SessionOptions


def _session_options_without_arena(*args, **kwargs):
    options = _orig_session_options(*args, **kwargs)
    options.enable_cpu_mem_arena = False
    return options


def _malloc_trim():
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass


def setup(args):
    global max_loaded_models

    max_loaded_models = args.max_loaded_models
    if max_loaded_models > 0:
        ort.SessionOptions = _session_options_without_arena
    with lock:
        if max_loaded_models > 0:
            _evict()
        else:
            loaded.clear()


def _package_translations(translation):
    package_translations = []
    seen = set()
    stack = [translation]
    while stack:
        obj = stack.pop()
        if obj is None or id(obj) in seen:
            continue
        seen.add(id(obj))

        underlying = getattr(obj, "underlying", None)
        t1 = getattr(obj, "t1", None)
        t2 = getattr(obj, "t2", None)
        if underlying is not None:
            stack.append(underlying)
        elif t1 is not None and t2 is not None:
            stack.append(t1)
            stack.append(t2)
        elif isinstance(obj, PackageTranslation):
            package_translations.append(obj)
    return package_translations


def _evict():
    evicted = False
    while len(loaded) > max_loaded_models:
        _, package_translation = loaded.popitem(last=False)
        package_translation.translator = None
        sentencizer = getattr(package_translation, "sentencizer", None)
        if sentencizer is not None and getattr(sentencizer, "detector", None) is not None:
            sentencizer.detector = None
        evicted = True
    return evicted


class CappedTranslation(ITranslation):
    def __init__(self, underlying):
        self.underlying = underlying
        self.from_lang = underlying.from_lang
        self.to_lang = underlying.to_lang

    def hypotheses(self, input_text, num_hypotheses=4):
        package_translations = _package_translations(self.underlying)
        if not package_translations or max_loaded_models <= 0:
            return self.underlying.hypotheses(input_text, num_hypotheses)

        with lock:
            for package_translation in package_translations:
                loaded[id(package_translation)] = package_translation
                loaded.move_to_end(id(package_translation))
            if _evict():
                _malloc_trim()
            return self.underlying.hypotheses(input_text, num_hypotheses)


def wrap(translation):
    if translation is None or max_loaded_models <= 0:
        return translation
    return CappedTranslation(translation)
