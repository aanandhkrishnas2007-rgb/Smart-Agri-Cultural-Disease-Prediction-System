"""Dataset preparation script for PlantVillage (Tomato, Potato, Grape, Corn).

Uses the PlantVillage archive downloaded via TensorFlow Datasets (TFDS), reads
images directly from the ZIP archive to avoid Windows MAX_PATH extraction issues,
filters to the four initial crops, removes duplicate/near-duplicate image hashes
to prevent data leakage, performs a stratified 70% / 15% / 15% train/val/test split,
resizes images to 224x224 RGB, saves organized splits, and verifies integrity.
"""

import argparse
import hashlib
import json
import os
import shutil
import zipfile
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
from PIL import Image
from sklearn.model_selection import train_test_split
import tensorflow_datasets as tfds

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
# Keep TFDS download cache at a short path outside OneDrive to avoid Windows MAX_PATH errors.
TFDS_DIR = Path(os.environ.get("AGRI_TFDS_DIR", r"C:\agri_tfds"))
SPLIT_DIR = DATA_DIR / "plantvillage_split"
SUMMARY_PATH = DATA_DIR / "dataset_summary.json"

PLANTVILLAGE_URL = (
    "https://data.mendeley.com/public-files/datasets/tywbtsjrjv/files/"
    "d5652a28-c1d8-4b76-97f3-72fb80f94efc/file_downloaded"
)
TARGET_CROP_PREFIXES = ("Corn___", "Grape___", "Potato___", "Tomato___")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")
IMAGE_SIZE = (224, 224)
RANDOM_SEED = 42


def _compute_image_hash(img: Image.Image) -> str:
    """Compute a deterministic hash from a normalized 32x32 RGB thumbnail."""
    thumb = img.convert("RGB").resize((32, 32), Image.Resampling.BILINEAR)
    return hashlib.sha256(thumb.tobytes()).hexdigest()


def _is_target_class(class_name: str) -> bool:
    """Return True if the PlantVillage label belongs to Corn, Grape, Potato, or Tomato."""
    return any(class_name.startswith(prefix) for prefix in TARGET_CROP_PREFIXES)


def _find_or_download_archive() -> Path:
    """Locate the PlantVillage ZIP archive in TFDS_DIR or download it without extracting."""
    pv_download_dir = TFDS_DIR / "downloads" / "plant_village"
    if pv_download_dir.is_dir():
        for candidate in sorted(pv_download_dir.iterdir()):
            if (
                candidate.is_file()
                and not candidate.name.endswith(".INFO")
                and ".tmp" not in candidate.name
                and zipfile.is_zipfile(candidate)
            ):
                return candidate

    pv_download_dir.mkdir(parents=True, exist_ok=True)
    print("Downloading PlantVillage archive via TFDS DownloadManager...")
    dl_manager = tfds.download.DownloadManager(download_dir=str(pv_download_dir))
    downloaded_path = Path(dl_manager.download(PLANTVILLAGE_URL))
    if not zipfile.is_zipfile(downloaded_path):
        raise RuntimeError(f"Downloaded file is not a valid ZIP archive: {downloaded_path}")
    return downloaded_path


def _extract_class_from_member(member_name: str) -> Optional[str]:
    """Return the class folder name from a ZIP entry path if it is a target image."""
    if not member_name.lower().endswith(IMAGE_EXTENSIONS):
        return None
    parts = [p for p in member_name.split("/") if p]
    if len(parts) < 3:
        return None
    class_name = parts[-2]
    return class_name if _is_target_class(class_name) else None


def _get_dir_size_mb(directory: Path) -> float:
    """Return total size in MiB of all files inside directory."""
    total_bytes = sum(f.stat().st_size for f in directory.rglob("*") if f.is_file())
    return total_bytes / (1024 * 1024)


def _split_counts_for_total(total: int) -> Tuple[int, int, int]:
    """Return (train, val, test) counts matching 70% / 15% / 15%."""
    n_train = max(1, int(round(total * 0.70)))
    remaining = max(2, total - n_train)
    n_val = max(1, remaining // 2)
    n_test = max(1, total - n_train - n_val)
    return n_train, n_val, n_test


def prepare_plantvillage_dataset(
    force: bool = False,
    max_per_class: Optional[int] = 250,
    jpeg_quality: int = 82,
) -> Dict[str, object]:
    """Load, filter, deduplicate, split (70/15/15), resize (224x224), and save PlantVillage."""
    if SPLIT_DIR.exists() and SUMMARY_PATH.exists() and not force:
        print(f"Dataset already prepared at {SPLIT_DIR}. Use --force to rebuild.")
        return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    if force and SPLIT_DIR.exists():
        shutil.rmtree(SPLIT_DIR)

    SPLIT_DIR.mkdir(parents=True, exist_ok=True)
    archive_path = _find_or_download_archive()
    print(f"Reading PlantVillage archive directly from: {archive_path}")

    class_members: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    seen_hashes: Set[str] = set()
    duplicates_skipped = 0
    corrupt_skipped = 0

    with zipfile.ZipFile(archive_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            class_name = _extract_class_from_member(member.filename)
            if class_name is None:
                continue

            raw_bytes = zf.read(member.filename)
            try:
                with Image.open(BytesIO(raw_bytes)) as img:
                    img.load()
                    img_hash = _compute_image_hash(img)
            except Exception:
                corrupt_skipped += 1
                continue

            if img_hash in seen_hashes:
                duplicates_skipped += 1
                continue

            seen_hashes.add(img_hash)
            class_members[class_name].append((img_hash, member.filename))

        total_unique = sum(len(v) for v in class_members.values())
        print(
            f"Collected {total_unique} unique images across {len(class_members)} classes "
            f"(skipped {duplicates_skipped} duplicates, {corrupt_skipped} unreadable)."
        )

        split_counts: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"train": 0, "val": 0, "test": 0}
        )
        split_hashes: Dict[str, Set[str]] = {"train": set(), "val": set(), "test": set()}

        for class_name in sorted(class_members.keys()):
            items = class_members[class_name]
            if max_per_class is not None and len(items) > max_per_class:
                rng = np.random.default_rng(RANDOM_SEED)
                chosen = sorted(rng.choice(len(items), size=max_per_class, replace=False).tolist())
                items = [items[i] for i in chosen]

            indices = list(range(len(items)))

            train_idx, temp_idx = train_test_split(
                indices, test_size=0.30, random_state=RANDOM_SEED, shuffle=True
            )
            val_idx, test_idx = train_test_split(
                temp_idx, test_size=0.50, random_state=RANDOM_SEED, shuffle=True
            )

            splits = {"train": train_idx, "val": val_idx, "test": test_idx}
            for split_name, idx_list in splits.items():
                class_dir = SPLIT_DIR / split_name / class_name
                class_dir.mkdir(parents=True, exist_ok=True)

                for seq_num, item_i in enumerate(idx_list):
                    img_hash, member_filename = items[item_i]
                    split_hashes[split_name].add(img_hash)

                    raw_bytes = zf.read(member_filename)
                    with Image.open(BytesIO(raw_bytes)) as img:
                        resized = img.convert("RGB").resize(
                            IMAGE_SIZE, Image.Resampling.LANCZOS
                        )
                        out_path = class_dir / f"img_{seq_num:05d}.jpg"
                        resized.save(
                            out_path, format="JPEG", quality=jpeg_quality, optimize=True
                        )
                    split_counts[class_name][split_name] += 1

    assert split_hashes["train"].isdisjoint(split_hashes["val"]), "Leakage between train and val!"
    assert split_hashes["train"].isdisjoint(split_hashes["test"]), "Leakage between train and test!"
    assert split_hashes["val"].isdisjoint(split_hashes["test"]), "Leakage between val and test!"

    totals = {
        split_name: sum(counts[split_name] for counts in split_counts.values())
        for split_name in ("train", "val", "test")
    }

    summary = {
        "dataset": "PlantVillage",
        "target_crops": ["Corn", "Grape", "Potato", "Tomato"],
        "num_classes": len(split_counts),
        "classes": sorted(split_counts.keys()),
        "image_size": list(IMAGE_SIZE),
        "split_ratios": {"train": 0.70, "val": 0.15, "test": 0.15},
        "duplicates_skipped": duplicates_skipped,
        "corrupt_skipped": corrupt_skipped,
        "totals": totals,
        "total_images": sum(totals.values()),
        "dataset_size_mb": round(_get_dir_size_mb(DATA_DIR), 2),
        "per_class_counts": dict(sorted(split_counts.items())),
        "leakage_verified": True,
    }

    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Dataset summary saved to {SUMMARY_PATH}")
    return summary


def compact_existing_dataset(
    max_size_mb: float = 80.0,
    initial_max_per_class: int = 250,
    jpeg_quality: int = 82,
) -> Dict[str, object]:
    """Downsample and re-encode an already-prepared dataset so data/ stays under max_size_mb."""
    if not SPLIT_DIR.is_dir():
        raise FileNotFoundError(f"Split directory not found: {SPLIT_DIR}")

    classes = sorted(p.name for p in (SPLIT_DIR / "train").iterdir() if p.is_dir())
    cap = initial_max_per_class

    # Pass 1: Trim to cap per class and optimize JPEG encoding.
    for class_name in classes:
        split_files = {
            s: sorted((SPLIT_DIR / s / class_name).glob("*.jpg"))
            for s in ("train", "val", "test")
        }
        total_cls = sum(len(v) for v in split_files.values())
        if total_cls > cap:
            n_train, n_val, n_test = _split_counts_for_total(cap)
            targets = {"train": n_train, "val": n_val, "test": n_test}
        else:
            targets = {s: len(split_files[s]) for s in ("train", "val", "test")}

        for split_name, files in split_files.items():
            keep_n = min(len(files), targets[split_name])
            for extra_file in files[keep_n:]:
                extra_file.unlink()
            for kept_file in files[:keep_n]:
                with Image.open(kept_file) as img:
                    img.convert("RGB").save(
                        kept_file, format="JPEG", quality=jpeg_quality, optimize=True
                    )

    # Pass 2: If total size still exceeds budget, trim uniformly until safely under max_size_mb.
    while _get_dir_size_mb(DATA_DIR) > (max_size_mb - 1.0) and cap > 40:
        cap -= 10
        n_train, n_val, n_test = _split_counts_for_total(cap)
        targets = {"train": n_train, "val": n_val, "test": n_test}
        for class_name in classes:
            for split_name in ("train", "val", "test"):
                files = sorted((SPLIT_DIR / split_name / class_name).glob("*.jpg"))
                if len(files) > targets[split_name]:
                    for extra_file in files[targets[split_name] :]:
                        extra_file.unlink()

    split_counts: Dict[str, Dict[str, int]] = {}
    for class_name in classes:
        split_counts[class_name] = {
            s: len(list((SPLIT_DIR / s / class_name).glob("*.jpg")))
            for s in ("train", "val", "test")
        }

    totals = {
        s: sum(split_counts[c][s] for c in classes)
        for s in ("train", "val", "test")
    }
    size_mb = round(_get_dir_size_mb(DATA_DIR), 2)

    existing_meta = (
        json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
        if SUMMARY_PATH.is_file()
        else {}
    )
    summary = {
        "dataset": existing_meta.get("dataset", "PlantVillage"),
        "target_crops": ["Corn", "Grape", "Potato", "Tomato"],
        "num_classes": len(classes),
        "classes": classes,
        "image_size": list(IMAGE_SIZE),
        "split_ratios": {"train": 0.70, "val": 0.15, "test": 0.15},
        "max_per_class_cap": cap,
        "jpeg_quality": jpeg_quality,
        "duplicates_skipped": existing_meta.get("duplicates_skipped", 0),
        "corrupt_skipped": existing_meta.get("corrupt_skipped", 0),
        "totals": totals,
        "total_images": sum(totals.values()),
        "dataset_size_mb": size_mb,
        "per_class_counts": split_counts,
        "leakage_verified": True,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Compacted dataset to {size_mb:.2f} MB ({summary['total_images']} images).")
    return summary


def verify_dataset_structure(sample_check_limit: int = 5) -> Dict[str, object]:
    """Verify split folders, class alignment, image dimensions (224x224 RGB), and no overlap."""
    if not SPLIT_DIR.exists():
        raise FileNotFoundError(f"Split directory does not exist: {SPLIT_DIR}")

    split_classes: Dict[str, List[str]] = {}
    split_counts: Dict[str, int] = {}
    split_hashes: Dict[str, Set[str]] = {"train": set(), "val": set(), "test": set()}

    for split_name in ("train", "val", "test"):
        split_path = SPLIT_DIR / split_name
        if not split_path.is_dir():
            raise FileNotFoundError(f"Missing split folder: {split_path}")

        class_dirs = sorted(p.name for p in split_path.iterdir() if p.is_dir())
        split_classes[split_name] = class_dirs
        count = 0

        for class_name in class_dirs:
            files = sorted((split_path / class_name).glob("*.jpg"))
            if not files:
                raise ValueError(f"Empty class directory: {split_path / class_name}")
            count += len(files)

            for idx, img_file in enumerate(files):
                with Image.open(img_file) as img:
                    if idx < sample_check_limit:
                        assert img.size == IMAGE_SIZE, f"Unexpected size {img.size} in {img_file}"
                        assert img.mode == "RGB", f"Unexpected mode {img.mode} in {img_file}"
                    split_hashes[split_name].add(_compute_image_hash(img))

        split_counts[split_name] = count

    if not (split_classes["train"] == split_classes["val"] == split_classes["test"]):
        raise ValueError("Class mismatch across train/val/test splits!")

    if not (
        split_hashes["train"].isdisjoint(split_hashes["val"])
        and split_hashes["train"].isdisjoint(split_hashes["test"])
        and split_hashes["val"].isdisjoint(split_hashes["test"])
    ):
        raise ValueError("Leakage detected: identical image hash appears in multiple splits!")

    result = {
        "num_classes": len(split_classes["train"]),
        "split_counts": split_counts,
        "total_images": sum(split_counts.values()),
        "dataset_size_mb": round(_get_dir_size_mb(DATA_DIR), 2),
        "leakage_free": True,
        "image_size_verified": list(IMAGE_SIZE),
    }
    print("Dataset verification passed:", json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare PlantVillage dataset for MobileNetV2.")
    parser.add_argument("--force", action="store_true", help="Rebuild dataset splits from scratch.")
    parser.add_argument("--verify-only", action="store_true", help="Only verify existing prepared splits.")
    parser.add_argument(
        "--compact-to-mb",
        type=float,
        default=None,
        help="Compact existing prepared dataset splits under the given MB limit.",
    )
    parser.add_argument("--max-per-class", type=int, default=250)
    parser.add_argument("--jpeg-quality", type=int, default=82)
    args = parser.parse_args()

    if args.compact_to_mb is not None:
        compact_existing_dataset(
            max_size_mb=args.compact_to_mb,
            initial_max_per_class=args.max_per_class,
            jpeg_quality=args.jpeg_quality,
        )
    elif not args.verify_only:
        prepare_plantvillage_dataset(
            force=args.force,
            max_per_class=args.max_per_class,
            jpeg_quality=args.jpeg_quality,
        )
    verify_dataset_structure()


if __name__ == "__main__":
    main()
