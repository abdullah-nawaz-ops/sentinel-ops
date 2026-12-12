import os
import sys
import time
import logging
from datetime import datetime

LOG_FILE = "target_app.log"
CRASH_FLAG = "trigger_crash.flag"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

def run_service():
    if os.path.exists(CRASH_FLAG):
        os.remove(CRASH_FLAG)

    logging.info(f"Payment-Worker service started (PID: {os.getpid()})")
    tick = 0
    while True:
        if os.path.exists(CRASH_FLAG):
            logging.error("CRITICAL: MemoryLeakException in Payment-Worker pool (0x8F4A) - connection pool exhausted!")
            logging.error("Service terminating unexpectedly with exit code 137.")
            os.remove(CRASH_FLAG)
            sys.exit(1)

        tick += 1
        if tick % 5 == 0:
            logging.info(f"Heartbeat OK | Processed batch #{tick} | Latency: 18ms")
        time.sleep(1)

if __name__ == "__main__":
    run_service()
