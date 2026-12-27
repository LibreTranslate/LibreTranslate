import sys
from unittest.mock import Mock

import langdetect
import pytest

from libretranslate import detect

LANGCODES = ("en", "es", "fr", "de", "it", "pt", "ru", "zh", "zt", "ja", "ar", "nb")

NORWEGIAN = "Været er fint i dag, og vi skal gå en tur i parken etterpå."

TEXTS = [
    "",
    "Hello",
    "1234567890 1234567890 1234567890",
    "The weather is nice today and we are going to the park.",
    "El clima está agradable hoy y vamos a ir al parque.",
    "Il fait beau aujourd'hui et nous allons au parc.",
    "Das Wetter ist heute schön und wir gehen in den Park.",
    "Oggi il tempo è bello e andiamo al parco.",
    "O tempo está bom hoje e vamos ao parque.",
    "Сегодня хорошая погода, и мы идём в парк.",
    "今天天气很好，我们吃完午饭以后要和朋友们一起去公园散步。",
    "今天天氣很好，我們吃完午飯以後要和朋友們一起去公園散步。",
    "今日は天気が良いので、昼ご飯の後に友達と一緒に公園へ散歩に行きます。",
    "الطقس جميل اليوم وسنذهب إلى الحديقة.",
    NORWEGIAN,
    "Hello, ¿cómo estás? Je suis très content de te voir.",
]


def detect_all(backend):
    detector = detect.Detector(LANGCODES, backend)
    return [
        [(lang.code, lang.confidence) for lang in detector.detect(text)]
        for text in TEXTS
    ]


def test_langdetect_rs_matches_langdetect():
    langdetect_rs = pytest.importorskip("langdetect_rs")

    expected = detect_all(detect.get_backend(False))
    assert expected[TEXTS.index(NORWEGIAN)][0][0] == "nb"

    backend = detect.get_backend(True)
    assert backend is langdetect_rs
    assert backend.DetectorFactory.seed == 0
    assert langdetect.DetectorFactory.seed == 0
    assert detect_all(backend) == expected


def test_fast_detect_requires_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "langdetect_rs", None)

    assert detect.get_backend(False) is langdetect
    with pytest.raises(ModuleNotFoundError, match="langdetect_rs"):
        detect.get_backend(True)


def test_fast_detect_is_per_app(monkeypatch):
    langdetect_rs = pytest.importorskip("langdetect_rs")

    from libretranslate.app import create_app
    from libretranslate.main import get_parser

    parser = get_parser()
    parser.set_defaults(fast_detect=False, metrics=False, api_keys=False)
    args = ["--load-only", "en,es"]

    fast = create_app(parser.parse_args(args + ["--fast-detect"]))
    default = create_app(parser.parse_args(args))

    rust = Mock(wraps=langdetect_rs.detect_langs)
    python = Mock(wraps=langdetect.detect_langs)
    monkeypatch.setattr(langdetect_rs, "detect_langs", rust)
    monkeypatch.setattr(langdetect, "detect_langs", python)

    response = fast.test_client().post("/detect", json={"q": NORWEGIAN})
    assert response.status_code == 200
    rust.assert_called_once_with(NORWEGIAN)
    python.assert_not_called()

    response = default.test_client().post("/detect", json={"q": NORWEGIAN})
    assert response.status_code == 200
    python.assert_called_once_with(NORWEGIAN)
    rust.assert_called_once_with(NORWEGIAN)
