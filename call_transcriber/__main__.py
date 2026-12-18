import logging
import signal
import sys
import threading

from call_transcriber.api_client import ApiClient
from call_transcriber.config import Config, ConfigError
from call_transcriber.service import scan_once
from call_transcriber.store import ProcessedStore
from call_transcriber.transcribers import build_transcriber

log = logging.getLogger("call_transcriber")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        config = Config.from_env()
        transcriber = build_transcriber(config.transcriber, config.whisper_model)
    except ConfigError as exc:
        log.error("configuration problem: %s", exc)
        return 2

    config.watch_dir.mkdir(parents=True, exist_ok=True)
    config.state_db.parent.mkdir(parents=True, exist_ok=True)
    store = ProcessedStore(config.state_db)
    client = ApiClient(config.api_url)

    stop = threading.Event()

    def request_stop(signum, frame):
        log.info("stop requested, finishing the current scan")
        stop.set()

    signal.signal(signal.SIGINT, request_stop)   # Ctrl+C
    signal.signal(signal.SIGTERM, request_stop)  # docker stop

    log.info("watching %s every %ss (transcriber: %s)",
             config.watch_dir, config.poll_interval, config.transcriber)
    try:
        while not stop.is_set():
            try:
                results = scan_once(
                    config.watch_dir, transcriber, client, store,
                    min_age_seconds=config.min_file_age,
                )
                if any(results.values()):
                    log.info("scan finished: %s", results)
            except Exception:  # e.g. the folder is temporarily unavailable
                log.exception("scan failed, will try again")
            stop.wait(config.poll_interval)
    finally:
        store.close()
        log.info("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())