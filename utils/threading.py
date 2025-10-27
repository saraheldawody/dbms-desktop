import threading
from typing import Callable, Any


class Worker:
    """Run blocking tasks in a background thread and report back via a callback."""

    def __init__(self):
        self._thread: threading.Thread | None = None

    def run(
        self,
        fn: Callable[[], Any],
        on_done: Callable[[Any], None],
        on_error: Callable[[Exception], None] | None = None,
    ):
        def target():
            try:
                result = fn()
                on_done(result)
            except Exception as e:
                if on_error:
                    on_error(e)
                else:
                    raise

        self._thread = threading.Thread(target=target, daemon=True)
        self._thread.start()
