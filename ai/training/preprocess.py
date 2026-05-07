import numpy as np


def normalize_frame(frame: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(frame, axis=1)
    valid = norms > 1e-6
    if valid.any():
        scale = norms[valid].mean()
        frame = frame / (scale + 1e-6)
    return frame


def fingertip_dists(frame: np.ndarray) -> np.ndarray:
    idx = [21 + 8, 21 + 12, 21 + 16]
    p = frame[idx]
    if np.allclose(p, 0):
        return np.zeros(3, dtype=np.float32)
    d1 = np.linalg.norm(p[0] - p[1])
    d2 = np.linalg.norm(p[1] - p[2])
    d3 = np.linalg.norm(p[0] - p[2])
    dists = np.array([d1, d2, d3], dtype=np.float32)
    frame_norm = np.linalg.norm(frame.reshape(-1, 3)) + 1e-6
    return dists / frame_norm


def compute_velocity(sequence: np.ndarray) -> np.ndarray:
    velocity = np.diff(sequence, axis=0, prepend=sequence[0:1])
    smoothed = np.copy(velocity)
    for i in range(1, len(velocity) - 1):
        smoothed[i] = (velocity[i - 1] + velocity[i] + velocity[i + 1]) / 3.0
    return smoothed.astype(np.float32)
