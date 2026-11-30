# Models and third-party assets

| Task | Model and terms | Input, behavior and limitations |
| --- | --- | --- |
| Face regions | InsightFace SCRFD-500M ONNX via UniFace, pinned by SHA-256. InsightFace code is MIT and its pretrained model terms restrict the supplied weights to non-commercial research. | Aspect-preserving 960-pixel full-frame input, score cutoff 0.40, bounding box heads only. The edge does not request the landmark heads. Tiny, occluded and difficult faces are still missed. |
| Plate regions | Open Image Models YOLOv9-t 384 plate-only ONNX release, pinned by SHA-256. The publishing repository uses MIT. The release does not give a separate weight license or sufficiently detailed training provenance to rule out overlap with public datasets. | 384-pixel input, score cutoff 0.20, no OCR. Ground truth tests include multiple regions and simulated lighting, partial cover and angle/size stress. |
| Vehicle detection | YOLOX-S official COCO ONNX export from Megvii, identical by SHA-256 to the OpenCV Zoo float export. Both publish the model in Apache 2.0 repositories. | OpenCV DNN RGB letterboxing, vehicle classes and class-aware NMS. Score cutoff defaults to 0.35 and can be configured. |
| Recorded test input | Intel IoT DevKit sample video, CC BY 4.0 according to the source repository. | Illustrative calibration on a traffic clip. The optional 48-second defense clip repeats three actual frames and is labeled recorded video. |

The face detector runs on the whole image and on up to four overlapping windows for sources with a long side over 960 pixels, using 640-pixel input for each crop. In dark or low-contrast views it also tries CLAHE on the luminance channel. The plate detector uses the full frame because that measured better than the tested multiview alternative. Detected regions are padded and blurred, with an opaque core. Multiple views prioritize coverage and can increase false positives, runtime and the amount of the scene masked.

The asset fetcher verifies the local model files and video. Images and weights stay outside the repository. Alternate cascade XML models can be supplied through `PARKING_FACE_CASCADE` and `PARKING_PLATE_CASCADE`. Such overrides have their own validation requirements. See the [privacy evaluation](PRIVACY_EVALUATION.md).

- [InsightFace licensing](https://github.com/deepinsight/insightface#license), [UniFace weights attribution](https://yakhyo.github.io/uniface/license-attribution/)
- [Open Image Models plate release](https://github.com/ankandrew/open-image-models/releases/tag/assets), [publisher license](https://github.com/ankandrew/open-image-models/blob/main/LICENSE)
- [YOLOX release](https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0), [OpenCV Zoo reference](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox)
- [Intel recorded source](https://github.com/intel-iot-devkit/sample-videos/blob/57978890822836f2b4743852f04f62fc511757e4/car-detection.mp4), [source license](https://github.com/intel-iot-devkit/sample-videos/blob/57978890822836f2b4743852f04f62fc511757e4/LICENSE)
