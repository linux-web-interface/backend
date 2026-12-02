
import os
import json
import pty
import pwd
import fcntl
import struct
import termios
import subprocess
import threading
import queue
import select
import signal

from flask import Blueprint, session
from flask_sock import Sock


terminalBp = Blueprint("terminal", __name__)
sock = Sock()

@sock.route("/api/terminal/test")
def terminal_test(ws):
    print("[WS TEST] Client connected")

    try:
        ws.send(json.dumps({
            "type": "output",
            "data": "WebSocket connection successful!\r\n"
        }))

        while True:
            message = ws.receive()

            if message is None:
                break

            print("[WS TEST] Received:", message)

            ws.send(json.dumps({
                "type": "output",
                "data": f"Received: {message}\r\n"
            }))

    except Exception:
        import traceback
        traceback.print_exc()

    finally:
        print("[WS TEST] Client disconnected")

# ==========================================
# TERMINAL CONFIGURATION
# ==========================================

TERMINAL_USER = "lwi-terminal"
TERMINAL_SHELL = "/bin/bash"

MIN_COLS = 20
MAX_COLS = 300

MIN_ROWS = 5
MAX_ROWS = 120


# ==========================================
# PTY HELPERS
# ==========================================

def set_terminal_size(fd, cols, rows):
    """Mengatur ukuran terminal PTY."""

    cols = max(MIN_COLS, min(int(cols), MAX_COLS))
    rows = max(MIN_ROWS, min(int(rows), MAX_ROWS))

    size = struct.pack(
        "HHHH",
        rows,
        cols,
        0,
        0,
    )

    fcntl.ioctl(
        fd,
        termios.TIOCSWINSZ,
        size,
    )


def send_message(ws, message):
    """Mengirim JSON ke frontend."""

    try:
        ws.send(json.dumps(message))
    except Exception:
        pass


# ==========================================
# WEBSOCKET ROUTE
# ==========================================

@sock.route("/api/terminal/ws")
def terminal_ws(ws):

    # TODO:
    # Sesuaikan dengan sistem autentikasi LWI.
    # Jangan membuka terminal untuk user yang belum login.

    if not session.get("user_id"):
        ws.close()
        return

    master_fd = None
    slave_fd = None
    process = None

    stopped = threading.Event()
    input_queue = queue.Queue()

    try:
        # ----------------------------------
        # USER CONFIGURATION
        # ----------------------------------

        terminal_user = pwd.getpwnam(TERMINAL_USER)

        # ----------------------------------
        # CREATE PTY
        # ----------------------------------

        master_fd, slave_fd = pty.openpty()

        set_terminal_size(
            master_fd,
            80,
            24,
        )

        env = os.environ.copy()

        env.update({
            "TERM": "xterm-256color",
            "HOME": terminal_user.pw_dir,
            "USER": terminal_user.pw_name,
            "LOGNAME": terminal_user.pw_name,
            "SHELL": TERMINAL_SHELL,
        })

        # ----------------------------------
        # START SHELL
        # ----------------------------------

        process = subprocess.Popen(
            [TERMINAL_SHELL, "--login"],
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            cwd=terminal_user.pw_dir,
            env=env,
            user=TERMINAL_USER,
            group=TERMINAL_USER,
            start_new_session=True,
            close_fds=True,
        )

        os.close(slave_fd)
        slave_fd = None

        # ----------------------------------
        # INPUT THREAD
        # ----------------------------------

        def read_input():
            while not stopped.is_set():
                try:
                    raw_message = ws.receive()

                    if raw_message is None:
                        break

                    input_queue.put(raw_message)

                except Exception:
                    break

            stopped.set()

        input_thread = threading.Thread(
            target=read_input,
            daemon=True,
        )

        input_thread.start()

        # ----------------------------------
        # MAIN PTY LOOP
        # ----------------------------------

        while not stopped.is_set():

            # Read shell output
            readable, _, _ = select.select(
                [master_fd],
                [],
                [],
                0.05,
            )

            if readable:
                try:
                    output = os.read(
                        master_fd,
                        4096,
                    )

                    if output:
                        send_message(
                            ws,
                            {
                                "type": "output",
                                "data": output.decode(
                                    "utf-8",
                                    errors="replace",
                                ),
                            },
                        )

                except OSError:
                    break

            # Process frontend messages
            try:
                raw_message = input_queue.get_nowait()
            except queue.Empty:
                raw_message = None

            if raw_message is not None:
                try:
                    message = json.loads(raw_message)
                except (json.JSONDecodeError, TypeError):
                    continue

                message_type = message.get("type")

                # Keyboard input
                if message_type == "input":
                    data = message.get("data", "")

                    if isinstance(data, str):
                        os.write(
                            master_fd,
                            data.encode("utf-8"),
                        )

                # Terminal resize
                elif message_type == "resize":
                    set_terminal_size(
                        master_fd,
                        message.get("cols", 80),
                        message.get("rows", 24),
                    )

            # Check shell process
            if process.poll() is not None:
                break

    except Exception:
      import traceback
      traceback.print_exc()

    finally:
        stopped.set()

        # ----------------------------------
        # CLEANUP SHELL
        # ----------------------------------

        if process and process.poll() is None:
            try:
                os.killpg(
                    process.pid,
                    signal.SIGTERM,
                )

                process.wait(timeout=2)

            except Exception:
                try:
                    os.killpg(
                        process.pid,
                        signal.SIGKILL,
                    )
                except Exception:
                    pass

        # ----------------------------------
        # CLEANUP FILE DESCRIPTORS
        # ----------------------------------

        if master_fd is not None:
            try:
                os.close(master_fd)
            except OSError:
                pass

        if slave_fd is not None:
            try:
                os.close(slave_fd)
            except OSError:
                pass
