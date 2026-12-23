"""ESP32-CAM JPEG source for the isolated SCRFD box-top prayer viewer."""
import argparse
import http.client
import sys
import threading
import time
from urllib.parse import urlsplit

class NetworkCamera:
    def __init__(self, url, fps=15., timeout=3.):
        self.url, self.fps, self.timeout = url, fps, timeout
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.latest = None
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.worker.start()

    def run(self):
        import cv2
        import numpy as np
        parsed = urlsplit(self.url)
        cls = http.client.HTTPSConnection if parsed.scheme == 'https' else http.client.HTTPConnection
        connection = cls(parsed.hostname, parsed.port, timeout=self.timeout)
        path = (parsed.path or '/') + ('?' + parsed.query if parsed.query else '')
        number = 0
        try:
            while not self.stop.is_set():
                started = time.monotonic()
                try:
                    connection.request('GET', path, headers={'Cache-Control': 'no-cache'})
                    response = connection.getresponse()
                    if response.status != 200:
                        raise RuntimeError(f'HTTP {response.status} {response.reason}: {self.url}')
                    data = response.read(8 * 1024 * 1024 + 1)
                    if len(data) > 8 * 1024 * 1024:
                        raise ValueError('Camera image exceeds 8 MB')
                    frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
                    if frame is None:
                        raise ValueError('Camera endpoint did not return a JPEG image')
                    number += 1
                    with self.lock:
                        self.latest = (number, frame)
                    self.stop.wait(max(0., 1 / self.fps - (time.monotonic() - started)))
                except Exception as error:
                    connection.close()
                    with self.lock:
                        self.latest = None
                    print(f'ESP32-CAM reconnecting: {error}', flush=True)
                    self.stop.wait(.5)
        finally:
            connection.close()

    def snapshot(self):
        with self.lock:
            return self.latest, None

    def close(self):
        self.stop.set()
        self.worker.join(timeout=self.timeout + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument('--camera-url', required=True, help='HTTP(S) JPEG endpoint of the camera')
    parser.add_argument('--camera-fps', type=float, default=15.)
    parser.add_argument('--camera-timeout', type=float, default=3.)
    options, remaining = parser.parse_known_args()
    parsed = urlsplit(options.camera_url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        parser.error('--camera-url must be an HTTP(S) JPEG endpoint')
    if options.camera_fps <= 0 or options.camera_timeout <= 0:
        parser.error('Camera FPS and timeout must be positive')
    import viewer
    viewer.detector.Webcam = lambda index: NetworkCamera(options.camera_url, options.camera_fps, options.camera_timeout)
    print(f'ESP32-CAM source: {options.camera_url}', flush=True)
    sys.argv = [sys.argv[0], *remaining]
    viewer.main()

if __name__ == '__main__':
    main()
