# Models and third-party assets

| Task | Model and license | Configuration and limitations |
| --- | --- | --- |
| Face regions | OpenCV `haarcascade_frontalface_default.xml` from the pinned OpenCV wheel. Its file header contains the Intel Open Source Computer Vision Library license and attribution. | Default 1.1 scale factor and four neighbors. Aimed at frontal faces, with limitations in profile, low light, distant views and occlusion. |
| License plate regions | OpenCV `haarcascade_russian_plate_number.xml` distributed in OpenCV 4.12.0 under the OpenCV repository license, Apache 2.0. | Aimed at plate geometries similar to the training domain. Small, angled, occluded, two-line, and geographically different plates can be missed. The model localizes plate-like regions without OCR. |
| Vehicles | YOLOX-S official 640 × 640 COCO ONNX export from Megvii's release, identical by SHA-256 to the OpenCV Zoo float export. Both sources distribute the model under Apache 2.0. | OpenCV DNN on CPU, RGB letterboxing, car/motorcycle/bus/truck classes and class-aware NMS at 0.5. The class score threshold defaults to 0.35. Performance depends on perspective, vehicle size and lighting. |
| Demo video | Intel IoT DevKit `car-detection.mp4`, from the cited revision of its sample videos. The repository declares CC BY 4.0. | The original clip is downloaded locally and looped. It shows real traffic. The calibration's regions and geographic points are illustrative. |

Optional face and plate cascade paths are set with `PARKING_FACE_CASCADE` and `PARKING_PLATE_CASCADE`. Both models must load before processing starts. The asset script verifies the SHA-256 of the default YOLOX model and video. No model or video binaries are committed. The wheel retains model notices and the project does not report accuracy figures for a target parking site.

The optional defense excerpt repeats three actual frames of the Intel clip at five frames per second. Its pacing is edited for the demonstration. The service runs its own detection on those frames and labels the source as recorded video.

- [OpenCV license](https://github.com/opencv/opencv/blob/4.12.0/LICENSE), [frontal cascade and original license](https://github.com/opencv/opencv/blob/4.12.0/data/haarcascades/haarcascade_frontalface_default.xml), [plate cascade](https://github.com/opencv/opencv/blob/4.12.0/data/haarcascades/haarcascade_russian_plate_number.xml)
- [Official YOLOX release](https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0), [YOLOX license](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/LICENSE), [OpenCV Zoo model reference](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox)
- [Intel sample clip](https://github.com/intel-iot-devkit/sample-videos/blob/57978890822836f2b4743852f04f62fc511757e4/car-detection.mp4), [Intel sample video license](https://github.com/intel-iot-devkit/sample-videos/blob/57978890822836f2b4743852f04f62fc511757e4/LICENSE)
