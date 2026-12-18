import logging
import time

from call_transcriber.api_client import ApiError
from call_transcriber.filename import InvalidFilenameError, parse_filename
from call_transcriber.scanner import find_ready_files

log = logging.getLogger(__name__)

DONE = "done"
FAILED = "failed"
RETRY_LATER = "retry_later"


def process_file(path, transcriber, client, store,
                 max_attempts=3, backoff=1.0, sleep=time.sleep):
    """Handle one recording. Returns DONE, FAILED or RETRY_LATER."""
    name = path.name

    try:
        info = parse_filename(name)
    except InvalidFilenameError as exc:
        log.error("skipping %s: %s", name, exc)
        store.mark_failed(name, str(exc))
        return FAILED

    try:
        text = transcriber(path)
    except Exception as exc:  # any audio/model problem fails this file only
        log.error("transcription failed for %s: %s", name, exc)
        store.mark_failed(name, f"transcription failed: {exc}")
        return FAILED

    payload = {
        "file_name": name,
        "phone_number": info.phone_number,
        "timestamp": info.timestamp.isoformat(),
        "text": text,
    }

    for attempt in range(1, max_attempts + 1):
        try:
            client.send(payload)
        except ApiError as exc:
            if not exc.retryable:
                log.error("API rejected %s: %s", name, exc)
                store.mark_failed(name, str(exc))
                return FAILED
            log.warning("attempt %d/%d failed for %s: %s", attempt, max_attempts, name, exc)
            if attempt < max_attempts:
                sleep(backoff * 2 ** (attempt - 1))
        else:
            store.mark_done(name)
            log.info("processed %s", name)
            return DONE

    log.warning("giving up on %s for now; it will be retried on the next scan", name)
    return RETRY_LATER


def scan_once(folder, transcriber, client, store, min_age_seconds=5, **options):
    """One pass over the folder. Never raises because of a single bad file."""
    results = {DONE: 0, FAILED: 0, RETRY_LATER: 0}
    for path in find_ready_files(folder, min_age_seconds):
        if store.status(path.name) is not None:
            continue
        try:
            result = process_file(path, transcriber, client, store, **options)
        except Exception as exc:  # a bug must not kill the whole service
            log.exception("unexpected error while processing %s", path.name)
            store.mark_failed(path.name, f"unexpected error: {exc}")
            result = FAILED
        results[result] += 1
    return results