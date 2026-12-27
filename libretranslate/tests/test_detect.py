import sys

import langdetect
import pytest

from libretranslate import detect

pytest.importorskip("langdetect_rs")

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


def detect_all():
    return [
        [(lang.code, lang.confidence) for lang in detect.Detector(LANGCODES).detect(text)]
        for text in TEXTS
    ]


@pytest.fixture
def langdetect_backend(monkeypatch):
    # Start from langdetect even if LT_FAST_DETECT or an earlier test switched to langdetect-rs;
    # monkeypatch restores the module globals that use_langdetect_rs() rebinds
    monkeypatch.setattr(detect, "detect_langs", langdetect.detect_langs)
    monkeypatch.setattr(detect, "LangDetectException", langdetect.LangDetectException)
    monkeypatch.setattr(detect, "ErrorCode", langdetect.lang_detect_exception.ErrorCode)


def test_langdetect_rs_matches_langdetect(langdetect_backend):
    expected = detect_all()
    assert expected[TEXTS.index(NORWEGIAN)][0][0] == "nb"

    detect.use_langdetect_rs()

    assert detect.detect_langs.__module__.startswith("langdetect_rs")
    assert detect_all() == expected


def test_fast_detect_switches_at_startup(langdetect_backend, monkeypatch):
    from libretranslate.app import create_app
    from libretranslate.main import get_args

    monkeypatch.setattr(sys, "argv", ["", "--load-only", "en,es", "--fast-detect"])
    create_app(get_args())

    assert detect.detect_langs.__module__.startswith("langdetect_rs")
