"""Webcam preview of the P4 SCRFD W8A8 graph using ESP-PPQ reference execution."""
import argparse
import hashlib
import json
import os
import sys
import threading
import types
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if os.environ.get('ESP_PPQ_PATH'):
    sys.path.insert(0, os.environ['ESP_PPQ_PATH'])
import cv2
import numpy as np
import torch
# Loading a frozen native graph never simplifies ONNX. Avoid the optional
# onnxsim import required by ESP-PPQ's broad API module.
simplifier = types.ModuleType('onnxsim')
def no_simplification(*args, **kwargs):
    raise RuntimeError('This viewer loads a frozen graph; ONNX simplification is not supported.')
simplifier.simplify = no_simplification
sys.modules.setdefault('onnxsim', simplifier)
from esp_ppq.api import load_native_graph
from esp_ppq.executor import TorchExecutor

NAMES = [f'{head}_s{stride}' for stride in (8, 16, 32) for head in ('score', 'bbox', 'landmark')]


def letterbox(frame):
    h, w = frame.shape[:2]
    scale = min(320/w, 240/h)
    width, height = round(w*scale), round(h*scale)
    qvga = np.zeros((240, 320, 3), dtype=np.uint8)
    x, y = (320-width)//2, (240-height)//2
    qvga[y:y+height, x:x+width] = cv2.resize(frame, (width, height))
    square = np.zeros((320, 320, 3), dtype=np.uint8)
    square[40:280] = qvga
    return square


class Detector:
    def __init__(self):
        self.report = json.loads((HERE/'quantization.json').read_text())
        model = HERE/'models/scrfd_500m_320_int8_p4.espdl'
        if hashlib.sha256(model.read_bytes()).hexdigest() != self.report['model_sha256']:
            raise RuntimeError('Model checksum mismatch')
        native = HERE/'models/scrfd_500m_int8.native'
        verification = json.loads((HERE/'verification.json').read_text())
        if hashlib.sha256(native.read_bytes()).hexdigest() != verification['native_sha256']:
            raise RuntimeError('Quantized reference graph checksum mismatch')
        self.executor = TorchExecutor(load_native_graph(str(native)), device='cpu')

    def forward(self, square):
        rgb = cv2.cvtColor(square, cv2.COLOR_BGR2RGB)
        tensor = torch.from_numpy(((rgb.astype(np.float32)-127.5)/128).transpose(2, 0, 1).copy())[None]
        with torch.inference_mode():
            outputs = self.executor.forward(tensor, output_names=NAMES)
        return [output.detach().cpu().numpy() for output in outputs]

    def self_test(self):
        rgb = np.frombuffer((HERE/'main/qvga_rgb.bin').read_bytes(), np.uint8).reshape(240, 320, 3)
        actual = self.forward(letterbox(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)))
        golden = np.frombuffer((HERE/'main/golden_outputs.bin').read_bytes(), np.int8)
        parts = []
        for output, record in zip(actual, self.report['outputs']):
            parts.append(np.clip(np.rint(output/record['scale']), -128, 127).astype(np.int8).transpose(0, 2, 3, 1).ravel())
        np.testing.assert_array_equal(np.concatenate(parts), golden)
        return actual


def decode(outputs, threshold):
    boxes, scores, landmarks = [], [], []
    for level, stride in enumerate((8, 16, 32)):
        score, bbox, points = outputs[level*3:level*3+3]
        score = score.transpose(0, 2, 3, 1).reshape(-1)
        bbox = bbox.transpose(0, 2, 3, 1).reshape(-1, 4)*stride
        points = points.transpose(0, 2, 3, 1).reshape(-1, 5, 2)*stride
        height, width = outputs[level*3].shape[2:]
        yy, xx = np.mgrid[:height, :width]
        centers = np.repeat(np.stack((xx, yy), axis=-1).reshape(-1, 2)*stride, 2, axis=0)
        indices = np.flatnonzero(score >= threshold)
        for i in indices:
            cx, cy = centers[i]
            left, top, right, bottom = bbox[i]
            x1, y1, x2, y2 = cx-left, cy-top, cx+right, cy+bottom
            if x2 <= x1 or y2 <= y1 or not (40 <= (y1+y2)/2 < 280):
                continue
            boxes.append([float(x1), float(y1), float(x2-x1), float(y2-y1)])
            scores.append(float(score[i]))
            landmarks.append(points[i]+centers[i])
    if not boxes:
        return []
    keep = np.asarray(cv2.dnn.NMSBoxes(boxes, scores, threshold, .4)).reshape(-1)
    return [(boxes[i], scores[i], landmarks[i]) for i in keep]


class Webcam:
    def __init__(self, index):
        self.index = index
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.latest = None
        self.error = None
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.worker.start()

    def run(self):
        backend = cv2.CAP_AVFOUNDATION if sys.platform == 'darwin' else cv2.CAP_ANY
        camera = cv2.VideoCapture(self.index, backend)
        try:
            if not camera.isOpened():
                raise RuntimeError('Cannot open webcam. Allow Terminal camera access in macOS settings or try --camera 1.')
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
            number = 0
            while not self.stop.is_set():
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError('Webcam stopped returning frames.')
                number += 1
                with self.lock:
                    self.latest = (number, frame)
        except Exception as error:
            with self.lock:
                self.error = str(error)
        finally:
            camera.release()

    def snapshot(self):
        with self.lock:
            return self.latest, self.error

    def close(self):
        self.stop.set()
        self.worker.join(timeout=2)


def render(square, detections, milliseconds, threshold):
    image = square.copy()
    for (x, y, w, h), score, points in detections:
        a = tuple(np.clip(np.rint([x, y]), 0, 319).astype(int))
        b = tuple(np.clip(np.rint([x+w, y+h]), 0, 319).astype(int))
        cv2.rectangle(image, a, b, (70, 255, 70), 1, cv2.LINE_AA)
        cv2.putText(image, f'{score:.2f}', (a[0], max(50, a[1]-3)), cv2.FONT_HERSHEY_SIMPLEX, .35, (70, 255, 70), 1, cv2.LINE_AA)
        for point in points:
            if np.all((point >= 0) & (point < 320)):
                cv2.circle(image, tuple(np.rint(point).astype(int)), 1, (0, 200, 255), -1, cv2.LINE_AA)
    cv2.putText(image, 'SCRFD INT8 | 320x320', (8, 16), cv2.FONT_HERSHEY_SIMPLEX, .42, (230, 230, 230), 1, cv2.LINE_AA)
    cv2.putText(image, f'Laptop ref: {milliseconds:.0f}ms | conf {threshold:.2f}', (8, 33), cv2.FONT_HERSHEY_SIMPLEX, .36, (200, 200, 200), 1, cv2.LINE_AA)
    cv2.putText(image, 'Q quit | M mirror | +/- confidence', (8, 307), cv2.FONT_HERSHEY_SIMPLEX, .38, (230, 230, 230), 1, cv2.LINE_AA)
    return cv2.resize(image, (640, 640), interpolation=cv2.INTER_NEAREST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--confidence', type=float, default=.5)
    parser.add_argument('--mirror', action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument('--threads', type=int, default=2)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--image', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if not 0 < args.confidence < 1:
        parser.error('--confidence must be between 0 and 1')
    if args.output and not args.image and not args.self_test:
        parser.error('--output requires --image or --self-test')
    cv2.setNumThreads(1)
    cv2.ipp.setUseIPP(False)
    torch.set_num_threads(args.threads)
    print('Loading SCRFD W8A8 reference graph...', flush=True)
    model = Detector()
    model.self_test()
    print('Passed: all 63,000 INT8 output values match the P4-verified reference.', flush=True)
    if args.self_test and not args.output:
        return
    if args.image or args.self_test:
        if args.image:
            frame = cv2.imread(str(args.image))
            if frame is None:
                raise RuntimeError('Cannot read image: '+str(args.image))
        else:
            frame = cv2.cvtColor(np.frombuffer((HERE/'main/qvga_rgb.bin').read_bytes(), np.uint8).reshape(240, 320, 3), cv2.COLOR_RGB2BGR)
        square = letterbox(frame)
        started = time.perf_counter()
        outputs = model.forward(square)
        elapsed = (time.perf_counter()-started)*1000
        detections = decode(outputs, args.confidence)
        image = render(square, detections, elapsed, args.confidence)
        print(f'{len(detections)} face(s); highest score {max([d[1] for d in detections], default=0):.3f}', flush=True)
        if args.output:
            if not cv2.imwrite(str(args.output), image):
                raise RuntimeError('Could not write output')
        else:
            cv2.imshow('SCRFD INT8', image)
            cv2.waitKey(0)
        return
    camera = Webcam(args.camera)
    number = -1
    try:
        while True:
            snapshot, error = camera.snapshot()
            if error:
                raise RuntimeError(error)
            if snapshot is not None and snapshot[0] != number:
                number, frame = snapshot
                if args.mirror:
                    frame = cv2.flip(frame, 1)
                square = letterbox(frame)
                started = time.perf_counter()
                outputs = model.forward(square)
                elapsed = (time.perf_counter()-started)*1000
                cv2.imshow('SCRFD INT8 — QVGA letterboxed 320x320', render(square, decode(outputs, args.confidence), elapsed, args.confidence))
            key = cv2.waitKey(10) & 255
            if key in (27, ord('q')):
                break
            if key == ord('m'):
                args.mirror = not args.mirror
            if key in (ord('+'), ord('=')):
                args.confidence = min(.95, args.confidence+.05)
            if key in (ord('-'), ord('_')):
                args.confidence = max(.05, args.confidence-.05)
    finally:
        camera.close()
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
