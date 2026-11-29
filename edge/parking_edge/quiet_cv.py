"""Set FFmpeg's native log level before importing OpenCV."""
import os

os.environ["OPENCV_FFMPEG_LOGLEVEL"] = "-8"
os.environ["OPENCV_VIDEOIO_DEBUG"] = "0"
os.environ["OPENCV_FFMPEG_DEBUG"] = "0"
os.environ["OPENCV_LOG_LEVEL"] = "SILENT"

import cv2
import numpy as np

cv2.setLogLevel(0)
cv2.setNumThreads(2)
