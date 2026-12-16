from wildlife.config import Settings
from wildlife.model import findings

TIGER = "x;mammalia;carnivora;felidae;panthera;tigris;tiger"
CAT_FAMILY = "x;mammalia;carnivora;felidae;;;cat family"


def det(label="animal", conf=0.9, cls=TIGER):
    d = {"label": label, "conf": conf, "bbox": [0.1, 0.1, 0.5, 0.5]}
    if cls:
        d["processed_classification"] = {"class": cls, "score": 0.8}
    return d


def names(*dets):
    return [f.name for f in findings({"detections": list(dets)}, Settings())]


def test_findings_filter():
    assert names(det()) == ["tiger"]
    assert names(det(label="human")) == []
    assert names(det(label="vehicle")) == []
    assert names(det(conf=0.1)) == []
    assert names(det(conf=0.6, cls=None)) == ["unidentified animal"]
    assert names(det(conf=0.3, cls=None)) == []
    assert names(det(conf=0.3, cls=CAT_FAMILY)) == []
    assert findings({"failures": ["DETECTOR"]}, Settings()) == []


def test_finding_keeps_box_and_species_score():
    (found,) = findings({"detections": [det()]}, Settings())
    assert found.box == (0.1, 0.1, 0.5, 0.5)
    assert found.score == 0.8
