import os
import signal
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config, store, web  # noqa: E402
from app.bot import log, manager  # noqa: E402


def main():
    cfg = config.load()
    os.makedirs(config.DATA_DIR, exist_ok=True)
    print("=" * 52)
    print(" Cheat Lab Bot")
    print("=" * 52)
    print(" web cấu hình : http://localhost:%s" % web.PORT)
    print(" token        : %s" % ("đã có" if cfg.get("bot_token") else "CHƯA CÓ — mở web để điền"))
    print(" api key      : %s" % ("đã có" if cfg.get("api_key") else "CHƯA CÓ — mở web để điền"))
    print("=" * 52, flush=True)

    store.stats()
    if config.is_ready(cfg):
        manager.start()
    else:
        log("chờ cấu hình từ trang web…")

    def shutdown(*_):
        log("đang dừng…")
        try:
            manager._runner and manager._runner.stop()
        except Exception:
            pass
        os._exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    if os.environ.get("WEB_ENABLED", "1") == "0":
        try:
            manager._runner.join()
        except KeyboardInterrupt:
            shutdown()
    else:
        web.serve()


if __name__ == "__main__":
    main()
