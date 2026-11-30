# Annotated privacy detection evaluation

## Original plate misses

The repeated check used the same three ALPR examples and their annotated four corners. The Russian plate cascade found no box on sample 1, covered the annotated plate with a substantially oversized box on sample 2, and returned a box elsewhere on sample 3. Sample 1's annotated rectangle was about 67 × 33 pixels, close to the cascade's 60 × 20 base-window scale. Sample 3 was much larger at about 307 × 128 pixels. A simple minimum-size explanation therefore fits neither the full set nor the second miss. The old cascade's learned plate geometry and grayscale patterns are plausible contributors. Its internal rejection stages were not instrumented to isolate a causal factor.

The MVP result of one covered plate used ground-truth coverage. Under the stricter one-to-one IoU ≥ 0.50 test, even the oversized second detection does not count as a match. The default neural plate pass matched all three, with zero unmatched predictions in this small check. [Original sample annotations](https://github.com/sergiomsilva/alpr-unconstrained/tree/a5b333e710fe474e10ee385c4bb5582e058a3978/samples/train-detector)

## Datasets and scoring

- **Plates.** OpenALPR Benchmarks revision `9790ed20d475be1e940a7e2a3f492a97c2ebed9b`. A fixed SHA-256 ordering of filenames selects 60 photographs per region from Brazil, Europe and the US. There are 180 original images and 180 annotated plates. Additional plates in some scenes may be unlabeled. [OpenALPR benchmarks](https://github.com/openalpr/benchmarks/tree/9790ed20d475be1e940a7e2a3f492a97c2ebed9b)
- **Faces.** The linked public Face Mask Detection mirror at revision `4eaa24b026e6bc33a81997152a5f759bd170b4b9`, based on the Kaggle dataset. Fixed SHA-256 ordering selects 30 images with any incorrectly worn mask, 30 remaining images with an unmasked face, and 30 remaining masked images. The 90 originals contain 648 annotated faces, including crowded and partially covered views. [Dataset publisher](https://www.kaggle.com/datasets/andrewmvd/face-mask-detection), [pinned copy and annotations](https://github.com/nadhirfr/face_mask_detect/tree/4eaa24b026e6bc33a81997152a5f759bd170b4b9/dataset_2)
- **Stress views.** A fixed subset of 36 plate and 30 face images per variant was darkened, partially covered, and transformed for rotation and reduced size. Darkening uses a reproducible nonlinear intensity reduction. Partial cover hides the rightmost 25% of an annotated box while keeping the original target box to measure full-region localization. The combined geometry variant rotates 20° and shrinks to 75%, transforming the labels as well. The rotated-only and smaller-only variants isolate the effects.

Each detection is matched in descending score order to at most one remaining ground-truth box at intersection over union ≥ 0.50. Precision is TP/(TP+FP). Recall is TP/(TP+FN). Detections from multiple face views are deduplicated for scoring. The actual redactor retains the coverage of all input views and adds padding and optional fixed masks. The figures measure localization and do not measure whether people can identify objects from an exported image. The application exports no camera images.

## Measured originals

| Target and model | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plates · original Haar | 27 | 146 | 153 | 15.61% | 15.00% |
| Plates · deployed YOLOv9-t full frame | 179 | 20 | 1 | 89.95% | 99.44% |
| Plates · YOLOv9-t with multiple views candidate | 178 | 61 | 2 | 74.48% | 98.89% |
| Faces · original Haar | 61 | 24 | 587 | 71.76% | 9.41% |
| Faces · OpenCV ResNet-10 multiview candidate | 140 | 11 | 508 | 92.72% | 21.60% |
| Faces · SCRFD full-frame candidate | 444 | 88 | 204 | 83.46% | 68.52% |
| Faces · deployed SCRFD multiview | 446 | 90 | 202 | 83.21% | 68.83% |

The deployed plate pass matched 60/60 annotations from Brazil, 60/60 from Europe and 59/60 from the US. Face localization matched 207/354 labels in images with any incorrectly worn mask, 155/189 in the remaining images with an unmasked face, and 84/105 in the remaining masked images. These groups are photo-selection groups. Individual face labels inside a group can differ.

## Measured stress views

| Target and condition | Haar TP / FP / FN | Deployed TP / FP / FN | Deployed precision | Deployed recall |
| --- | --- | --- | ---: | ---: |
| Plates · darkened | 8 / 23 / 28 | 36 / 4 / 0 | 90.00% | 100.00% |
| Plates · partly covered | 3 / 20 / 33 | 36 / 5 / 0 | 87.80% | 100.00% |
| Plates · rotated and smaller | 0 / 0 / 36 | 36 / 1 / 0 | 97.30% | 100.00% |
| Plates · rotated only | 0 / 1 / 36 | 36 / 1 / 0 | 97.30% | 100.00% |
| Plates · smaller only, 50% scale | 4 / 8 / 32 | 33 / 4 / 3 | 89.19% | 91.67% |
| Faces · darkened | 19 / 7 / 248 | 151 / 34 / 116 | 81.62% | 56.55% |
| Faces · partly covered | 13 / 8 / 254 | 134 / 33 / 133 | 80.24% | 50.19% |
| Faces · rotated and smaller | 7 / 3 / 260 | 78 / 16 / 189 | 82.98% | 29.21% |
| Faces · rotated only | 8 / 8 / 244 | 99 / 18 / 153 | 84.62% | 39.29% |
| Faces · smaller only, 50% scale | 7 / 0 / 260 | 95 / 18 / 172 | 84.07% | 35.58% |

The single full-frame plate pass had better measured precision and recall than the tested multiview plate variant on the originals and kept at least as many matches in the darkened, partly covered and combined-geometry conditions. The face detector retained multiview because of the recall gains on the originals and darkened images. The ResNet-10 candidate also produced an oversized face box on a vehicle in the recorded demo. That observation led to the separate occupancy safeguard that downgrades heavily masked slots to unknown. Rotation cut some faces out of the frame, leaving 252 eligible annotations for the rotated-only variant.

## Interpretation and limits

This is a stratified public-data benchmark, with complementary stress variants. It does not represent a particular parking camera. Plate images contain a designated annotated plate and few clean negative scenes. Neither model's training overlap with these source subsets has been independently ruled out. Face samples heavily feature masks and crowds. Transformed variants reuse originals and do not create independent subjects or reproduce the full range of real night lighting, camera pitch, glare, motion blur, occlusion, or plate formats. Strong plate numbers and materially lower face recall cannot justify external image publication or a claim of legal compliance.

## Reproduce with private local data

Keep these clones under ignored `work/`. The repositories contain identifying image material and in some cases image filenames derived from plate labels. The evaluator prints only aggregate counts and numeric case numbers.

```bash
./scripts/fetch-edge-assets.sh
git clone --no-checkout --filter=blob:none https://github.com/openalpr/benchmarks.git work/s5/bench-plates
git -C work/s5/bench-plates checkout 9790ed20d475be1e940a7e2a3f492a97c2ebed9b -- endtoend
git clone --no-checkout --filter=blob:none https://github.com/nadhirfr/face_mask_detect.git work/s5/bench-faces
git -C work/s5/bench-faces checkout 4eaa24b026e6bc33a81997152a5f759bd170b4b9 -- dataset_2/images dataset_2/annotations
PYTHONPATH=edge python scripts/evaluate-privacy.py \
  --plates work/s5/bench-plates --faces work/s5/bench-faces/dataset_2
```

For the original examples, supply a private copy of the three annotated sample pairs using `--original-spots`. The ResNet-10 result is from the same face examples and protocol using the OpenCV DNN candidate at a score cutoff of 0.50. [OpenCV ResNet-10 weights](https://github.com/opencv/opencv_3rdparty/tree/dnn_samples_face_detector_20170830)
