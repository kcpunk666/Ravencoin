"""Loopback-only isolated libevent experiment. Not a Ravencoin node."""
import ctypes as C
import http.client
import socket
import os
import threading
import time
import sys
from collections import Counter

L = C.CDLL("libevent-2.1.so.7", mode=C.RTLD_GLOBAL)
T = C.CDLL("libevent_pthreads-2.1.so.7")
P, I, S = C.c_void_p, C.c_int, C.c_char_p
HTTP_CB = C.CFUNCTYPE(None, P, P)
EVENT_CB = C.CFUNCTYPE(None, I, C.c_short, P)
class Timeval(C.Structure):
    _fields_ = [("tv_sec", C.c_long), ("tv_usec", C.c_long)]
def fn(name, result, *args):
    f = getattr(L, name)
    f.restype, f.argtypes = result, args
    return f

version = fn("event_get_version", S)
base_new = fn("event_base_new", P)
base_free = fn("event_base_free", None, P)
dispatch = fn("event_base_dispatch", I, P)
loopexit = fn("event_base_loopexit", I, P, P)
loopbreak = fn("event_base_loopbreak", I, P)
http_new = fn("evhttp_new", P, P)
http_free = fn("evhttp_free", None, P)
bind = fn("evhttp_bind_socket_with_handle", P, P, S, C.c_uint16)
fd = fn("evhttp_bound_socket_get_fd", I, P)
unbind = fn("evhttp_del_accept_socket", None, P, P)
gencb = fn("evhttp_set_gencb", None, P, HTTP_CB, P)
send = fn("evhttp_send_reply", None, P, I, S, P)
getbuf = fn("evhttp_request_get_output_buffer", P, P)
addbuf = fn("evbuffer_add", I, P, S, C.c_size_t)
event_new = fn("event_new", P, P, I, C.c_short, EVENT_CB, P)
event_add = fn("event_add", I, P, C.POINTER(Timeval))
event_del = fn("event_del", I, P)
event_active = fn("event_active", None, P, I, C.c_short)
event_free = fn("event_free", None, P)
assert T.evthread_use_pthreads() == 0

def trial(mode, delay):
    base = base_new()
    server = http_new(base)
    listener = bind(server, b"127.0.0.1", 0)
    assert listener
    with socket.socket(fileno=os.dup(fd(listener))) as sock:
        port = sock.getsockname()[1]
    arrival = threading.Event()
    exited = threading.Event()
    result = {}
    reqptr = []
    @HTTP_CB
    def request(req, _):
        reqptr.append(req)
        arrival.set()
    @EVENT_CB
    def on_reply(*_):
        send(reqptr[0], 200, None, None)
        result["reply_callback"] = True
    @EVENT_CB
    def noop(*_):
        pass
    gencb(server, request, None)
    # A future timer keeps dispatch alive while HTTP workers still own requests.
    sentinel = event_new(base, -1, 0x10, noop, None) if "keep" in mode else None
    if sentinel:
        assert event_add(sentinel, C.byref(Timeval(60, 0))) == 0
    reply = event_new(base, -1, 0, on_reply, None)
    def serve():
        result["dispatch_rc"] = dispatch(base)
        exited.set()
    def client():
        cn = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
        try:
            cn.request("POST", "/", b"x", {"Connection":"close"})
            r = cn.getresponse()
            result["response"] = (r.status, r.read())
        except Exception as exc:
            result["response"] = type(exc).__name__
        finally:
            cn.close()
    th = threading.Thread(target=serve)
    cl = threading.Thread(target=client)
    th.start(); cl.start()
    assert arrival.wait(1)
    unbind(server, listener)
    # Mimic an executing worker after shutdown removes listening sockets.
    time.sleep(delay)
    result["exited_before_reply"] = exited.is_set()
    payload = b"success"
    assert addbuf(getbuf(reqptr[0]), payload, len(payload)) == 0
    event_active(reply, 0, 0)
    if sentinel:
        assert event_del(sentinel) == 0
    if "exit" in mode:
        assert loopexit(base, None) == 0
    if not exited.wait(.4):
        result["forced_break"] = True
        loopbreak(base)
    th.join(1); assert not th.is_alive()
    # Closing the server makes missing replies observable immediately.
    event_free(reply)
    if sentinel:
        event_free(sentinel)
    http_free(server)
    base_free(base)
    cl.join(2); assert not cl.is_alive()
    return result

if __name__ == "__main__":
    print("libevent", version().decode(), flush=True)
    for mode in ["original-exit", "natural", "keep-exit", "keep-natural"]:
        for delay in [0.0, 0.05]:
            counts = Counter()
            for _ in range(10):
                r = trial(mode, delay)
                counts["passed" if r.get("response") == (200,b"success") else "failed"] += 1
                for k in ("exited_before_reply", "reply_callback", "forced_break"):
                    counts[k] += bool(r.get(k))
            print(mode, "delay=",delay, dict(counts), flush=True)
