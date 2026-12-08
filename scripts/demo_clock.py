"""A fixed clock and fixed uuids for the demo build. `build_demo.py` copies this file as `sitecustomize.py` onto
PYTHONPATH, so every Python the build starts (the plugin's scripts and the figure scripts) sees the same time and the
same "random" ids, and a rebuild writes the same bytes. The time is $RSTACK_DEMO_PIN (ISO) and moves one second per
datetime.now() call.

The swap of `datetime.datetime` crashes numpy and pandas if it happens before they load, so for the figure scripts it is
done when `figrecipe` is first imported, after those three are in."""
import datetime as _d
import os
import sys

_PIN = _d.datetime.fromisoformat(os.environ["RSTACK_DEMO_PIN"])
_n = [0]
_u = [0]


def _install():
    class datetime(_d.datetime):
        __slots__ = ()

        @classmethod
        def now(cls, tz=None):
            _n[0] += 1
            return cls(*_PIN.timetuple()[:6]) + _d.timedelta(seconds=_n[0])

    import uuid

    def uuid4():
        _u[0] += 1
        return uuid.UUID(int=_u[0])

    _d.datetime = datetime
    uuid.uuid4 = uuid4


class _Finder:
    def find_spec(self, name, path=None, target=None):
        if name == "figrecipe":
            sys.meta_path.remove(self)
            import matplotlib.pyplot, numpy, pandas  # noqa: F401
            _install()
        return None


if os.path.basename(sys.argv[0] if sys.argv else "") in ("rstack_run.py", "rstack_dashboard.py", "sync_readme_tasks.py"):
    _install()  # the plugin's own scripts load neither numpy nor pandas
else:
    sys.meta_path.insert(0, _Finder())
