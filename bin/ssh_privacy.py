"""Private display for Quick SSH. OpenSSH still handles all authentication."""
import os
import pty
import re
import select
import signal
import termios

# Preserve terminal column counts. Do not mask host key fingerprints.
V4 = re.compile(rb'(?<![0-9])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])')
V6 = re.compile(rb'(?<![\da-fA-F:])(?:[\da-fA-F]{0,4}:){2,7}[\da-fA-F]{0,4}(?![\da-fA-F:])')

def mask(data):
    data = V4.sub(lambda m: b'x' * len(m[0]), data)
    return V6.sub(lambda m: b'x' * len(m[0]) if b'::' in m[0] or m[0].count(b':') == 7 else m[0], data)

def connect(command):
    # A child PTY covers prompts written to /dev/tty as well as banner output.
    # No capture of the user's input and no persistent transcript.
    master = None
    def resize(*_):
        if master is not None:
            try: termios.tcsetwinsize(master, termios.tcgetwinsize(0))
            except (OSError, termios.error): pass
    def read(fd):
        nonlocal master
        if master is None:
            master = fd
            resize()
        block = os.read(fd, 8192)
        # Join closely spaced writes at a possible address boundary.
        for _ in range(4):
            if not block or block[-1:] not in b'0123456789abcdefABCDEF.:': break
            if not select.select([fd], [], [], .025)[0]: break
            try: more = os.read(fd, 8192)
            except OSError: break
            if not more: break
            block += more
        return mask(block)
    previous = signal.signal(signal.SIGWINCH, resize)
    try:
        return os.waitstatus_to_exitcode(pty.spawn(command, master_read=read))
    finally:
        signal.signal(signal.SIGWINCH, previous)
