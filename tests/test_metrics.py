from workbench.metrics import field_metrics, document_exact_match


def test_field_metrics_hand_calculated():
    labels = ["A", None, "C", "D"]
    predictions = ["A", "wrong", "wrong", None]
    metrics = field_metrics(predictions, labels)
    assert metrics["tp"] == 1
    assert metrics["fp"] == 2
    assert metrics["fn"] == 2
    assert metrics["precision"] == 1 / 3
    assert metrics["recall"] == 1 / 3
    assert metrics["coverage"] == 3 / 4


def test_document_exact_match_requires_all_fields_equal():
    label = {"a": "A", "b": None}
    assert document_exact_match(label, {"a": "A", "b": None}) is True
    assert document_exact_match(label, {"a": "A", "b": "B"}) is False
