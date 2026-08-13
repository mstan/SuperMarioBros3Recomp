import json
import os
import socket
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path


ROOT = Path("F:/Projects/nesrecomp/_wt-smb3-latest-nesrecomp")
BUILD = ROOT / "build-latest-nesrecomp" / "Release"
EXE = BUILD / "SuperMarioBros3Recomp.exe"
ROM = ROOT / "Super Mario Bros. 3 (USA).nes"
SAVE = BUILD / "savestates" / "slot01.sav"
PORT = 4370


def png_rgba(path):
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"not a PNG: {path}")
    pos = 8
    width = height = color_type = bit_depth = None
    chunks = []
    while pos < len(data):
        n = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", payload[:10])
        elif typ == b"IDAT":
            chunks.append(payload)
        elif typ == b"IEND":
            break
    if bit_depth != 8 or color_type not in (2, 6):
        raise ValueError(f"unsupported PNG format depth={bit_depth} color={color_type}")
    bpp = 4 if color_type == 6 else 3
    raw = zlib.decompress(b"".join(chunks))
    stride = width * bpp
    rows = []
    prev = bytearray(stride)
    i = 0
    for _ in range(height):
        filt = raw[i]
        i += 1
        row = bytearray(raw[i:i + stride])
        i += stride
        for x in range(stride):
            left = row[x - bpp] if x >= bpp else 0
            up = prev[x]
            up_left = prev[x - bpp] if x >= bpp else 0
            if filt == 1:
                row[x] = (row[x] + left) & 0xFF
            elif filt == 2:
                row[x] = (row[x] + up) & 0xFF
            elif filt == 3:
                row[x] = (row[x] + ((left + up) >> 1)) & 0xFF
            elif filt == 4:
                p = left + up - up_left
                pa = abs(p - left)
                pb = abs(p - up)
                pc = abs(p - up_left)
                pr = left if pa <= pb and pa <= pc else (up if pb <= pc else up_left)
                row[x] = (row[x] + pr) & 0xFF
            elif filt != 0:
                raise ValueError(f"bad PNG filter {filt}")
        rows.append(bytes(row))
        prev = row
    return width, height, bpp, rows


def image_stats(path):
    w, h, bpp, rows = png_rgba(path)
    total = w * h
    black = sky = nonblack = 0
    for row in rows:
        for x in range(0, len(row), bpp):
            r, g, b = row[x], row[x + 1], row[x + 2]
            if r < 8 and g < 8 and b < 8:
                black += 1
            else:
                nonblack += 1
            if 120 <= r <= 190 and 180 <= g <= 230 and 190 <= b <= 240:
                sky += 1
    return {
        "path": str(path),
        "width": w,
        "height": h,
        "black_ratio": black / total,
        "sky_ratio": sky / total,
        "nonblack_ratio": nonblack / total,
    }


class TcpClient:
    def __init__(self):
        self.sock = socket.create_connection(("127.0.0.1", PORT), timeout=5)
        self.sock.settimeout(10)
        self.next_id = 1

    def close(self):
        self.sock.close()

    def cmd(self, name, **kwargs):
        req = {"cmd": name, "id": self.next_id}
        self.next_id += 1
        req.update(kwargs)
        self.sock.sendall((json.dumps(req) + "\n").encode("utf-8"))
        while True:
            line = self._readline()
            obj = json.loads(line)
            if obj.get("id") == req["id"]:
                if not obj.get("ok"):
                    raise RuntimeError(f"{name} failed: {obj}")
                return obj

    def _readline(self):
        data = bytearray()
        while True:
            ch = self.sock.recv(1)
            if not ch:
                raise EOFError("debug server closed")
            if ch == b"\n":
                return data.decode("utf-8", errors="replace")
            data.extend(ch)


def frame_now(c):
    return c.cmd("frame")["frame"]


def run_to(c, target, timeout=20):
    current = frame_now(c)
    if target <= current:
        return current
    c.cmd("run_to_frame", frame=target)
    deadline = time.time() + timeout
    last = current
    while time.time() < deadline:
        time.sleep(0.05)
        last = frame_now(c)
        if last >= target:
            return last
    raise RuntimeError(f"timed out waiting for frame {target}; last={last}")


def wait_tcp(timeout=15):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            c = TcpClient()
            c.cmd("ping")
            return c
        except Exception as e:
            last = e
            time.sleep(0.1)
    raise RuntimeError(f"TCP did not become ready: {last}")


def launch():
    for proc in subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-Process -Name SuperMarioBros3Recomp -ErrorAction SilentlyContinue | Stop-Process -Force"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ),:
        if proc.returncode != 0:
            print(proc.stderr)
    env = os.environ.copy()
    env["NESRECOMP_START_PAUSED"] = "1"
    env["NESRECOMP_DEBUG_PORT"] = str(PORT)
    stdout = open(BUILD / "tcp_validate_stdout.log", "w", encoding="utf-8")
    stderr = open(BUILD / "tcp_validate_stderr.log", "w", encoding="utf-8")
    return subprocess.Popen(
        [str(EXE), str(ROM)],
        cwd=BUILD,
        env=env,
        stdout=stdout,
        stderr=stderr,
    )


def main():
    if not EXE.exists():
        raise SystemExit(f"missing exe: {EXE}")
    if not ROM.exists():
        raise SystemExit(f"missing ROM: {ROM}")
    if not SAVE.exists():
        raise SystemExit(f"missing save: {SAVE}")

    proc = launch()
    c = None
    try:
        c = wait_tcp()
        print("ping", c.cmd("ping"))
        for wait_before_down in (0, 5, 15, 30, 60):
            print(f"scenario_wait_before_down={wait_before_down}")
            c.cmd("load_state", path=SAVE.as_posix())
            c.cmd("clear_input")
            loaded = frame_now(c)
            run_to(c, loaded + 2 + wait_before_down)
            c.cmd("pause")
            start = frame_now(c)
            before_png = BUILD / f"tcp_pipe_wait{wait_before_down:03d}_before.png"
            c.cmd("screenshot", path=before_png.as_posix())
            before_faults = c.cmd("runtime_faults")
            print("before", json.dumps({
                "frame": start,
                "image": image_stats(before_png),
                "faults": before_faults,
            }))

            c.cmd("set_input", buttons="0x04")
            captures = []
            for delta in (15, 30, 45, 60, 90, 120, 180, 240, 360, 600):
                frame = run_to(c, start + delta)
                c.cmd("pause")
                png = BUILD / f"tcp_pipe_wait{wait_before_down:03d}_down_{delta:03d}.png"
                c.cmd("screenshot", path=png.as_posix())
                captures.append((delta, frame, image_stats(png), c.cmd("runtime_faults")))
            c.cmd("clear_input")
            misses = c.cmd("dispatch_miss_info")
            hist = c.cmd("history")
            for item in captures:
                print(json.dumps({
                    "wait_before_down": wait_before_down,
                    "delta": item[0],
                    "frame": item[1],
                    "image": item[2],
                    "faults": item[3],
                }))
            print("misses", misses)
            print("history", hist)
        c.cmd("quit")
    finally:
        if c:
            c.close()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()
