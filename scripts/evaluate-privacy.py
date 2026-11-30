#!/usr/bin/env python3
"""Evaluate privacy detectors with aggregate output only. Set PYTHONPATH=edge."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter
import xml.etree.ElementTree as ET

from parking_edge.privacy import Cascade, Faces, MultiView, Plates, bounded, face_views, suppress
from parking_edge.quiet_cv import cv2, np


def sample(paths, count):
    return sorted(paths, key=lambda p: hashlib.sha256(p.name.encode()).digest())[:count]


def load_plates(root):
    for region in ("br", "eu", "us"):
        paths = list((root / "endtoend" / region).glob("*.txt"))
        selected = sample(paths, 60)
        if len(selected) != 60:
            raise ValueError("OpenALPR plates inputs are incomplete")
        for index, path in enumerate(selected):
            targets = []
            for line in path.read_text(encoding="utf-8").splitlines():
                _, x, y, w, h, *_ = line.split()
                x, y, w, h = map(int, (x, y, w, h))
                targets.append((x, y, x + w, y + h))
            yield path.with_suffix(".jpg"), region, targets, index < 12


def load_faces(root, split="legacy"):
    groups = defaultdict(list)
    for path in (root / "annotations").glob("*.xml"):
        root_node = ET.parse(path).getroot()
        targets = []
        labels = set()
        for obj in root_node.findall("object"):
            box = obj.find("bndbox")
            targets.append(tuple(int(box.findtext(key)) for key in ("xmin", "ymin", "xmax", "ymax")))
            labels.add(obj.findtext("name"))
        group = ("any_misworn" if "mask_weared_incorrect" in labels else
                 "any_unmasked" if "without_mask" in labels else "remaining_masked")
        groups[group].append((path, targets))
    if set(groups) != {"any_misworn", "any_unmasked", "remaining_masked"}:
        raise ValueError("Face annotations are incomplete")
    for group in sorted(groups):
        targets_by_path = dict(groups[group])
        ranking = sample(targets_by_path, 45)
        selected = ranking[30:45] if split == "holdout" else ranking[:30]
        if len(selected) != (15 if split == "holdout" else 30):
            raise ValueError("Face annotation groups are incomplete")
        for index, path in enumerate(selected):
            yield (root / "images" / (path.stem + ".png"), group, targets_by_path[path],
                   split == "holdout" or index < 10)


def intersection(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def area(box):
    return (box[2] - box[0]) * (box[3] - box[1])


def counts(detections, targets):
    remaining = set(range(len(targets)))
    matched = 0
    for detection in sorted(detections, key=lambda hit: hit.score, reverse=True):
        prediction = detection.box
        best = None
        best_iou = 0
        for index in remaining:
            truth = targets[index]
            overlap = intersection(prediction, truth)
            iou = overlap / (area(prediction) + area(truth) - overlap)
            if iou > best_iou:
                best, best_iou = index, iou
        if best_iou >= 0.5:
            remaining.remove(best)
            matched += 1
    return Counter({"tp": matched, "fp": len(detections) - matched, "fn": len(remaining)})


def variants(frame, targets, stress, mirror_geometry=False):
    yield "original", frame, targets
    if not stress:
        return
    lut = np.round(0.62 * 255 * (np.arange(256) / 255) ** 1.7).astype(np.uint8)
    yield "darkened", cv2.LUT(frame, lut), targets

    height, width = frame.shape[:2]
    transforms = [("rotated_and_smaller", 20, .75), ("rotated_only", 20, 1.), ("smaller_only", 0, .50)]
    if mirror_geometry:
        transforms.append(("reverse_rotated_and_smaller", -20, .75))
    for name, angle, scale in transforms:
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, scale)
        transformed = []
        for x0, y0, x1, y1 in targets:
            corners = np.float32([[x0, y0], [x0, y1], [x1, y0], [x1, y1]])
            rotated = corners @ matrix[:, :2].T + matrix[:, 2]
            transformed.append((*rotated.min(axis=0), *rotated.max(axis=0)))
        yield name, cv2.warpAffine(frame, matrix, (width, height), borderValue=(114,) * 3), transformed

    covered = frame.copy()
    for x0, y0, x1, y1 in targets:
        start = round(x0 + 0.75 * (x1 - x0))
        covered[int(y0):int(y1), start:int(x1)] = 114
    yield "partly_covered", covered, targets


def rates(result):
    tp, fp, fn = (result[key] for key in ("tp", "fp", "fn"))
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None}


def evaluate(entries, candidates, scenarios, mirror_geometry=False):
    totals = defaultdict(Counter)
    times = defaultdict(list)
    images = Counter()
    for path, group, targets, stress in entries:
        frame = cv2.imread(str(path))
        if frame is None:
            raise ValueError("A benchmark sample could not be decoded")
        height, width = frame.shape[:2]
        targets = [box for target in targets if (box := bounded(target, width, height)) is not None]
        for scenario, image, boxes in variants(frame, targets, stress, mirror_geometry):
            if scenarios and scenario not in scenarios:
                continue
            boxes = [box for target in boxes if (box := bounded(target, width, height)) is not None]
            images[scenario] += 1
            for name, model in candidates.items():
                started = perf_counter()
                hits = [type(hit)(box, hit.score) for hit in model(image)
                        if (box := bounded(hit.box, width, height)) is not None]
                if name in ("neural_multiview", "deployed_face"):
                    hits = suppress(hits)
                times[scenario, name].append((perf_counter() - started) * 1000)
                result = counts(hits, boxes)
                totals[scenario, "all", name].update(result)
                if scenario == "original":
                    totals[scenario, group, name].update(result)
    return {
        "images": dict(images),
        "results": {
            f"{scenario}/{group}/{name}": rates(result)
            for (scenario, group, name), result in sorted(totals.items())
        },
        "timing_ms": {
            f"{scenario}/{name}": {
                "p50": round(median(samples), 1),
                "p95": round(sorted(samples)[ceil(.95 * len(samples)) - 1], 1),
            }
            for (scenario, name), samples in sorted(times.items())
        },
    }


def original_spot(root, models):
    found = {}
    for index, name in enumerate(("00011", "00024", "00029"), 1):
        frame = cv2.imread(str(root / (name + ".jpg")))
        height, width = frame.shape[:2]
        tokens = (root / (name + ".txt")).read_text().strip().split(",")
        count = int(tokens[0])
        points = np.array(list(map(float, tokens[1:1 + count * 2]))).reshape(2, count)
        truth = (*((points.min(axis=1)) * (width, height)), *((points.max(axis=1)) * (width, height)))
        detections = {key: value(frame) for key, value in models.items()}
        coverage = max((intersection(hit.box, truth) / area(truth) for hit in detections["cascade"]), default=0)
        found[f"sample_{index}"] = {
            "width": round(truth[2] - truth[0], 1),
            "height": round(truth[3] - truth[1], 1),
            "old_cascade_best_plate_coverage": round(coverage, 4),
            "counts": {key: rates(counts(hits, [truth])) for key, hits in detections.items()},
        }
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("work/s5/assets"))
    parser.add_argument("--plates", type=Path)
    parser.add_argument("--faces", type=Path)
    parser.add_argument("--face-split", choices=("legacy", "holdout"), default="legacy")
    parser.add_argument("--original-spots", type=Path)
    parser.add_argument("--scenario", action="append", help="Run only the selected scenario. Can be repeated.")
    args = parser.parse_args()
    data = Path(cv2.data.haarcascades)
    results = {}
    if args.plates or args.original_spots:
        model = Plates(args.assets)
        cascade = Cascade(data / "haarcascade_russian_plate_number.xml")
        if args.original_spots:
            multi = MultiView(model)
            results["plate_spot"] = original_spot(args.original_spots, {"cascade": cascade,
                                                       "neural_full": model, "neural_multiview": lambda f: suppress(multi(f))})
        if args.plates:
            results["plates"] = evaluate(
                load_plates(args.plates),
                {"cascade": cascade, "neural_full": model, "neural_multiview": MultiView(model)},
                args.scenario,
            )
    if args.faces:
        model = Faces(args.assets)
        results["faces"] = evaluate(
            load_faces(args.faces, args.face_split),
            {"cascade": Cascade(data / "haarcascade_frontalface_default.xml"),
             "neural_full": model, "neural_multiview": MultiView(model), "deployed_face": face_views(args.assets)},
            args.scenario, mirror_geometry=(args.face_split == "holdout"),
        )
    if not results:
        parser.error("Select at least one annotated dataset")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
