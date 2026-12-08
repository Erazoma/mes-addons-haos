import cv2
import numpy as np
from PIL import Image

def detect_faces(image_path: str):
    """Return bounding boxes (x, y, w, h) for detected faces using Haar cascades."""
    img = cv2.imread(image_path)
    if img is None:
        return []
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    boxes = []
    for (x, y, w, h) in faces.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5):
        boxes.append((int(x), int(y), int(w), int(h)))
    return boxes

def crop_face(image_path: str, boxes: list[tuple[int, int, int, int]]):
    """Crop the largest face from image and return PIL Image of cropped region."""
    if not boxes:
        return None
    best = max(boxes, key=lambda b: b[2] * b[3])  # area
    x, y, w, h = best
    img = cv2.imread(image_path)
    if img is None:
        return None
    resized = cv2.resize(img, (0, 0))  # placeholder
    cropped = img[y:y+h, x:x+w]
    return Image.fromarray(cv2.cvtColor(cropped, cv2.COLOR_BGR2RGB))
