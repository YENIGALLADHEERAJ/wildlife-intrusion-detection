import pytest

from wildlife.config import Settings, load_settings
from wildlife.labels import UNIDENTIFIED, watch_name


@pytest.mark.parametrize(
    "label,expected",
    [
        ("x;mammalia;proboscidea;elephantidae;elephas;maximus;asian elephant", "elephant"),
        ("x;mammalia;cetartiodactyla;suidae;sus;scrofa;wild boar", "wild boar"),
        ("x;mammalia;primates;cercopithecidae;macaca;mulatta;rhesus macaque", "monkey"),
        ("x;mammalia;cetartiodactyla;cervidae;;;deer family", "deer"),
        ("x;mammalia;carnivora;ursidae;;;bear family", "bear"),
        ("x;mammalia;carnivora;felidae;panthera;pardus;leopard", "leopard"),
        ("x;mammalia;carnivora;felidae;panthera;tigris;tiger", "tiger"),
        ("x;mammalia;carnivora;felidae;;;cat family", UNIDENTIFIED),
        ("x;mammalia;carnivora;felidae;panthera;;panthera species", UNIDENTIFIED),
        ("x;;;;;;animal", UNIDENTIFIED),
        ("x;mammalia;primates;hominidae;homo;sapiens;human", None),
        ("x;mammalia;carnivora;canidae;canis;familiaris;domestic dog", None),
        ("x;mammalia;cetartiodactyla;bovidae;bos;taurus;domestic cattle", None),
        ("x;mammalia;cetartiodactyla;suidae;sus;scrofa;domestic pig", None),
        ("x;aves;;;;;bird", None),
        ("x;;;;;;blank", None),
        ("x;;;;;;vehicle", None),
        ("x;mammalia;carnivora;canidae;canis;;canis species", None),
        ("x;mammalia;cetartiodactyla;bovidae;;;bovidae family", None),
        ("x;mammalia;perissodactyla;equidae;equus;;equus species", None),
    ],
)
def test_watch_name(label, expected):
    assert watch_name(label, Settings().watch_list) == expected


def test_removed_animal_is_ignored():
    label = "x;mammalia;carnivora;felidae;panthera;tigris;tiger"
    assert watch_name(label, ["elephant"]) is None


def test_missing_settings_file_gives_defaults(tmp_path):
    assert load_settings(tmp_path / "none.json") == Settings()


def test_settings_file_overrides_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"watch_list": ["deer"], "cooldown_seconds": 5}', encoding="utf-8")
    loaded = load_settings(path)
    assert loaded.watch_list == ["deer"]
    assert loaded.cooldown_seconds == 5
    assert loaded.needed == 2


def settings_file(tmp_path, text):
    path = tmp_path / "settings.json"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "text,wrong",
    [
        ('{"sample_seconds": 0}', "sample_seconds"),
        ('{"sample_seconds": -1}', "sample_seconds"),
        ('{"cooldown_second": 5}', "cooldown_second"),
        ('{"needed": "2"}', "needed"),
        ('{"window": 1, "needed": 2}', "window"),
        ('{"min_detection": 5}', "min_detection"),
        ('{"watch_list": ["tigre"]}', "tigre"),
        ('{"watch_list": "tiger"}', "watch_list"),
        ('{"country": "IN"}', "country"),
        ('{"needed": 2,}', "settings.json"),
        ("[1]", "settings.json"),
    ],
)
def test_bad_settings_give_a_clear_error(tmp_path, text, wrong):
    with pytest.raises(ValueError, match=wrong):
        load_settings(settings_file(tmp_path, text))


def test_settings_ignore_capitals(tmp_path):
    path = settings_file(tmp_path, '{"watch_list": ["Tiger"], "country": "ind"}')
    loaded = load_settings(path)
    assert loaded.watch_list == ["tiger"]
    assert loaded.country == "IND"
