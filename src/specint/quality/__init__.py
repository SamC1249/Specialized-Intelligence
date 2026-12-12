from specint.quality.dedup import dedup_stats, deduplicate, normalize_url
from specint.quality.language import english_signal, known_language_signal
from specint.quality.metrics import score_breakdown, score_record, score_records

__all__ = [
    "dedup_stats",
    "deduplicate",
    "english_signal",
    "known_language_signal",
    "normalize_url",
    "score_breakdown",
    "score_record",
    "score_records",
]
