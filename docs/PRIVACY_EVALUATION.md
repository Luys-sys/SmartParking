# Annotated privacy detection evaluation

## Original plate misses

The repeated check used the same three ALPR examples and their annotated four corners. The Russian plate cascade found no box on sample 1, covered the annotated plate with a substantially oversized box on sample 2, and returned a box elsewhere on sample 3. Sample 1's annotated rectangle was about 67 × 33 pixels, close to the cascade's 60 × 20 base-window scale. Sample 3 was much larger at about 307 × 128 pixels. A simple minimum-size explanation therefore fits neither the full set nor the second miss. The old cascade's learned plate geometry and grayscale patterns are plausible contributors. Its internal rejection stages were not instrumented to isolate a causal factor.

The MVP result of one covered plate used ground-truth coverage. Under the stricter one-to-one IoU ≥ 0.50 test, even the oversized second detection does not count as a match. The default neural plate pass matched all three, with zero unmatched predictions in this small check. [Original sample annotations](https://github.com/sergiomsilva/alpr-unconstrained/tree/a5b333e710fe474e10ee385c4bb5582e058a3978/samples/train-detector)

## Datasets and scoring

- **Plates.** OpenALPR Benchmarks revision `9790ed20d475be1e940a7e2a3f492a97c2ebed9b`. A fixed SHA-256 ordering of filenames selects 60 photographs per region from Brazil, Europe and the US. There are 180 original images and 180 annotated plates. Additional plates in some scenes may be unlabeled. [OpenALPR benchmarks](https://github.com/openalpr/benchmarks/tree/9790ed20d475be1e940a7e2a3f492a97c2ebed9b)
- **Faces.** The linked public Face Mask Detection mirror at revision `4eaa24b026e6bc33a81997152a5f759bd170b4b9`, based on the Kaggle dataset. Fixed SHA-256 ordering selects 30 images with any incorrectly worn mask, 30 remaining images with an unmasked face, and 30 remaining masked images. The 90 originals contain 648 annotated faces, including crowded and partially covered views. [Dataset publisher](https://www.kaggle.com/datasets/andrewmvd/face-mask-detection), [pinned copy and annotations](https://github.com/nadhirfr/face_mask_detect/tree/4eaa24b026e6bc33a81997152a5f759bd170b4b9/dataset_2)
- **Stress views.** A fixed subset of 36 plate and 30 face images per variant was darkened, partially covered, and transformed for rotation and reduced size. Darkening uses a reproducible nonlinear intensity reduction. Partial cover hides the rightmost 25% of an annotated box while keeping the original target box to measure full-region localization. The combined geometry variant rotates 20° and shrinks to 75%, transforming the labels as well. The rotated-only and smaller-only variants isolate the effects.

Each detection is matched in descending score order to at most one remaining ground-truth box at intersection over union ≥ 0.50. Precision is TP/(TP+FP). Recall is TP/(TP+FN). Detections from multiple face views are deduplicated for scoring. The actual redactor retains the coverage of all input views and adds padding and optional fixed masks. The figures measure localization and do not measure whether people can identify objects from an exported image. The application exports no camera images.

## Historical benchmark on the original splits

| Target and model | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plates · original Haar | 27 | 146 | 153 | 15.61% | 15.00% |
| Plates · deployed YOLOv9-t full frame | 179 | 20 | 1 | 89.95% | 99.44% |
| Plates · YOLOv9-t with multiple views candidate | 178 | 61 | 2 | 74.48% | 98.89% |
| Faces · original Haar | 61 | 24 | 587 | 71.76% | 9.41% |
| Faces · OpenCV ResNet-10 multiview candidate | 140 | 11 | 508 | 92.72% | 21.60% |
| Faces · SCRFD full-frame candidate | 444 | 88 | 204 | 83.46% | 68.52% |
| Faces · previous SCRFD multiview | 446 | 90 | 202 | 83.21% | 68.83% |

The deployed plate pass matched 60/60 annotations from Brazil, 60/60 from Europe and 59/60 from the US. Face localization matched 207/354 labels in images with any incorrectly worn mask, 155/189 in the remaining images with an unmasked face, and 84/105 in the remaining masked images. These groups are photo-selection groups. Individual face labels inside a group can differ.

## Historical stress views

| Target and condition | Haar TP / FP / FN | Quality-pass TP / FP / FN | Quality-pass precision | Quality-pass recall |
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

## Final face profile on disjoint images

The 90 original benchmark images were used for development. Trials compared smaller inputs and confidence adjustments, an OpenCV ResNet-10 alternative, dense overlapping windows, roll-correction passes, and aspect-preserving SCRFD at 960 pixels. The selected 0.40 threshold and aspect-preserving 960-pixel frame path improved both precision and recall on the 30-image development subset. For example, original recall rose from 53.56% to 58.43% and combined rotation/downscaling recall from 29.21% to 38.58%. More expensive rotated passes offered a weaker accuracy and latency trade-off, and ResNet-10 reached 16.48% original recall on the development subset.

After selecting the profile, the evaluator used the next 15 filenames in SHA-256 order from each annotation stratum. These 45 disjoint originals included 507 annotated faces. The same input, truth boxes, matching and transformations were used for both deployment profiles. The old profile in this table is the 640-pixel SCRFD multiview implementation at `f3f9be5`. Earlier reported recall of 68.83% was measured on the original split, so the before-and-after comparison uses only the common holdout below.

| Holdout condition | Previous TP / FP / FN | Final TP / FP / FN | Previous precision → final | Previous recall → final |
| --- | --- | --- | ---: | ---: |
| Original | 385 / 77 / 122 | 409 / 77 / 98 | 83.33% → 84.16% | 75.94% → 80.67% |
| Darkened | 381 / 85 / 126 | 412 / 74 / 95 | 81.76% → 84.77% | 75.15% → 81.26% |
| Partly covered | 368 / 70 / 139 | 385 / 77 / 122 | 84.02% → 83.33% | 72.58% → 75.94% |
| +20° and 75% scale | 270 / 70 / 237 | 294 / 73 / 213 | 79.41% → 80.11% | 53.25% → 57.99% |
| −20° and 75% scale | 282 / 74 / 225 | 299 / 77 / 208 | 79.21% → 79.52% | 55.62% → 58.97% |
| Rotated only | 277 / 65 / 206 | 293 / 66 / 190 | 80.99% → 81.62% | 57.35% → 60.66% |
| Smaller only, 50% scale | 277 / 60 / 230 | 321 / 50 / 186 | 82.20% → 86.52% | 54.64% → 63.31% |

The final profile uses conditional local contrast enhancement and up to four overlapping 640-pixel crops only for an input whose long side exceeds 960 pixels. The box padding and opaque cores remain. Occupancy obstruction now measures the union of masked pixels, so overlapping detections do not inflate obstruction merely by being counted twice. A paired spot check on 24 recorded frames from 10 to 21.5 seconds produced identical labels for 72 slot observations, with 70 free and two occupied. The recorded face-only p50/p95 latency was 1,290.2/2,474.5 ms for the previous profile and 300.3/619.4 ms for the final profile. The paired pipeline p50/p95 was 3,361.0/5,908.2 ms before and 2,903.3/3,852.1 ms after. Those wall-clock measurements are a small workspace sample under shared load. They establish neither realtime throughput nor a latency bound on a target device.

The unchanged full-frame plate model was rerun on all 180 originals. Its 179 TP, 20 FP and one FN match the prior result. The updated face detector still misses faces under all conditions, especially in transformed and small images. Continue to use a geometry-only public visualization and private fixed masks for known sensitive areas.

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
PYTHONPATH=edge python scripts/evaluate-privacy.py \
  --faces work/s5/bench-faces/dataset_2 --face-split holdout
```

For the original examples, supply a private copy of the three annotated sample pairs using `--original-spots`. The ResNet-10 result is from the same face examples and protocol using the OpenCV DNN candidate at a score cutoff of 0.50. [OpenCV ResNet-10 weights](https://github.com/opencv/opencv_3rdparty/tree/dnn_samples_face_detector_20170830)
