import cv2
import numpy as np


MODEL_POINTS = np.array([
    (0.0, 0.0, 0.0),
    (0.0, -330.0, -65.0),
    (-225.0, 170.0, -135.0),
    (225.0, 170.0, -135.0),
    (-150.0, -150.0, -125.0),
    (150.0, -150.0, -125.0),
], dtype=np.float64)


LANDMARK_IDS = [1, 152, 33, 263, 61, 291]


def _normalize(angle):
    if angle > 90:
        angle -= 180
    elif angle < -90:
        angle += 180
    return angle


def estimate_head_pose(landmarks, w, h):
    """(pitch, yaw, roll) derece cinsinden döner; başarısızsa None."""
    pts2d = np.array([(landmarks[i].x * w, landmarks[i].y * h)
                      for i in LANDMARK_IDS], dtype=np.float64)
    cam = np.array([[w, 0, w / 2], [0, w, h / 2], [0, 0, 1]], dtype=np.float64)
    ok, rvec, _ = cv2.solvePnP(MODEL_POINTS, pts2d, cam, np.zeros((4, 1)),
                               flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return None
    rmat, _ = cv2.Rodrigues(rvec)
    angles, *_ = cv2.RQDecomp3x3(rmat)
    pitch, yaw, roll = (_normalize(a) for a in angles)
    return pitch, yaw, roll