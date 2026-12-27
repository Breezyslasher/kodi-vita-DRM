"""Adattamenti per PS Vita, caricati da Python prima di ogni addon."""
import _socket


def _no_reverse_dns(address):
    # Il DNS inverso serve solo a dare un nome estetico ai server locali e puo' bloccare per secondi.
    raise _socket.herror(1, "reverse DNS is disabled on PS Vita")


_socket.gethostbyaddr = _no_reverse_dns


# La libreria standard sta in un file zip: Python lo riapre per ogni modulo (centinaia di volte). Qui resta aperto.
import _io
import _thread
import zipimport

_open = {}
_lock = _thread.allocate_lock()
_original = zipimport._get_data


def _get_data(archive, entry):
    if entry[1] != 0:  # compresso: segue la strada normale
        return _original(archive, entry)
    with _lock:
        f = _open.get(archive)
        if f is None:
            f = _open[archive] = _io.open(archive, "rb", buffering=0)
        f.seek(entry[4])
        head = f.read(30)
        if head[:4] != b"PK\x03\x04":
            return _original(archive, entry)
        f.seek(entry[4] + 30 + int.from_bytes(head[26:28], "little") + int.from_bytes(head[28:30], "little"))
        data = f.read(entry[2])
    return data if len(data) == entry[2] else _original(archive, entry)


zipimport._get_data = _get_data


# For every module, Python asks each folder of sys.path if it has changed, 2 ms each here: with 28 of them, that was
# half of the time an add-on took to start. A folder that was looked at just now is believed for a few seconds: a
# module that it does not have is not looked for there. importlib.invalidate_caches() works as before.
import time
from importlib._bootstrap_external import FileFinder

_find_spec = FileFinder.find_spec


def _find_spec_vita(self, fullname, target=None):
    now = time.monotonic()
    if now - getattr(self, "_seen", -99) < 5 and self._path_mtime != -1:
        name = fullname.rpartition(".")[2]
        cache = self._path_cache
        if name not in cache and not any(name + suffix in cache for suffix, _ in self._loaders):
            return None
        return _find_spec(self, fullname, target)
    spec = _find_spec(self, fullname, target)
    self._seen = now
    return spec


FileFinder.find_spec = _find_spec_vita
