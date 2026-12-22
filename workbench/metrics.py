def field_metrics(predictions, labels):
    tp = fp = fn = 0
    non_null_predictions = 0
    for predicted, label in zip(predictions, labels):
        if predicted is not None:
            non_null_predictions += 1
        if predicted is not None and label is not None and predicted == label:
            tp += 1
        elif predicted is not None and label is None:
            fp += 1
        elif predicted is not None and label is not None:
            fp += 1
            fn += 1
        elif predicted is None and label is not None:
            fn += 1
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    coverage = non_null_predictions / len(labels) if labels else None
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "coverage": coverage,
    }


def document_exact_match(label, prediction):
    keys = set(label) | set(prediction)
    return all(prediction.get(name) == label.get(name) for name in keys)
