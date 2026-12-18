from app.voice.matcher import match, normalize

PHRASES = {"t2": "dame la pata", "t3": "baila"}


def test_normalize_strips_accents_and_punctuation():
    assert normalize("¡Qué  BAILÉ!") == "que baile"


def test_exact_and_accent_insensitive():
    assert match("Dame la pata", PHRASES)[0] == "t2"
    assert match("bailá", PHRASES)[0] == "t3"


def test_phrase_inside_longer_sentence():
    assert match("oye robot dame la pata por favor", PHRASES)[0] == "t2"


def test_small_recognition_error_still_matches():
    assert match("dame la pato", PHRASES)[0] == "t2"


def test_unrelated_text_does_not_match():
    assert match("hola buenos dias", PHRASES) is None
    assert match("", PHRASES) is None


def test_picks_best_of_several():
    assert match("baila", {"a": "baila mucho", "b": "baila"})[0] == "b"
