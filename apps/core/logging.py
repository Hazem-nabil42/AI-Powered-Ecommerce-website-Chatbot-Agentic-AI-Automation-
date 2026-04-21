import logging


class ContextDefaultsFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        for field in (
            "run_id",
            "platform",
            "category",
            "product_id",
            "processed_count",
            "retry_count",
            "updated_count",
            "dead_letter_reason",
            "alert_id",
            "channel",
            "dispatch_status",
        ):
            if not hasattr(record, field):
                setattr(record, field, "-")
        return True
