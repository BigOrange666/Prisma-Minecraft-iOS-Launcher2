#!/usr/bin/env python3
"""Independent fixture probe for Modrinth packs with an embedded lwjgl3ify bootstrap.

This script reads a real .mrpack/.zip with Python's zipfile and validates the
fixture metadata only. It does NOT compile or execute Objective-C, Foundation,
UnzipKit, or the embedded jar, and it is not an ObjC runtime test.

Usage:
    python scripts/modpack_embedded_bootstrap_probe.py <pack.zip>

Exit codes: 0 = fixture structure accepted, 1 = rejected/missing, 2 = usage.
"""

import io
import json
import re
import sys
import zipfile

BOOTSTRAP_INNER = "me/eigenraven/lwjgl3ify/relauncher/version.json"
SHA1_RE = re.compile(r"^[0-9a-fA-F]{40}$")


def fail(msg):
    print("FAIL:", msg)
    return 1


def safe_segment(value):
    if not isinstance(value, str) or not value or len(value) > 128:
        return False
    if value in (".", "..") or value.startswith("."):
        return False
    if any(ch in value for ch in "/\\:"):
        return False
    if any(ord(ch) < 32 for ch in value):
        return False
    return value == value.strip()


def safe_relative(path):
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        return False
    parts = path.split("/")
    return all(part not in ("", ".", "..") for part in parts)


def http_url(value):
    return isinstance(value, str) and re.match(r"^https?://", value, re.I) is not None


def descriptor(obj, label):
    if not isinstance(obj, dict):
        return f"{label} is not an object"
    if not http_url(obj.get("url")):
        return f"{label}.url is not http(s)"
    if not SHA1_RE.match(str(obj.get("sha1", ""))):
        return f"{label}.sha1 is not 40 hex"
    if not isinstance(obj.get("size"), int) or obj["size"] < 0:
        return f"{label}.size is not a non-negative int"
    return None


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    pack = argv[1]
    try:
        zf = zipfile.ZipFile(pack)
    except (OSError, zipfile.BadZipFile) as exc:
        return fail(f"cannot open pack: {exc}")

    with zf:
        try:
            index = json.loads(zf.read("modrinth.index.json"))
        except KeyError:
            return fail("modrinth.index.json not found")
        except (ValueError, UnicodeDecodeError) as exc:
            return fail(f"modrinth.index.json is not JSON: {exc}")
        deps = index.get("dependencies") or {}
        loader_keys = [k for k in ("forge", "neoforge", "fabric-loader", "quilt-loader") if k in deps]
        if loader_keys:
            print("SKIP: explicit loader dependency present:", ", ".join(loader_keys))
            return 0
        mc = deps.get("minecraft")
        if not isinstance(mc, str) or not mc:
            mc = None

        names = zf.namelist()
        candidates = {}
        for name in names:
            normalized = name
            if normalized.lower().startswith(".minecraft/"):
                normalized = normalized[len(".minecraft/"):]
            lower = normalized.lower()
            if not (lower.startswith("overrides/mods/") or lower.startswith("client-overrides/mods/")):
                continue
            base = normalized.rsplit("/", 1)[-1]
            if not (base.lower().startswith("lwjgl3ify-") and base.lower().endswith(".jar")):
                continue
            key = base.lower()
            if key not in candidates or lower.startswith("client-overrides/mods/"):
                candidates[key] = normalized

        if not candidates:
            print("SKIP: no lwjgl3ify bootstrap candidate (vanilla path remains)")
            return 0
        if len(candidates) > 1:
            return fail("ambiguous lwjgl3ify candidates: " + ", ".join(sorted(candidates)))
        entry = next(iter(candidates.values()))
        print("candidate:", entry)

        outer = zf.read(entry)
        print("outer jar bytes:", len(outer))
        try:
            inner_zip = zipfile.ZipFile(io.BytesIO(outer))
            with inner_zip:
                data = inner_zip.read(BOOTSTRAP_INNER)
        except KeyError:
            return fail(f"candidate lacks {BOOTSTRAP_INNER}")
        except (OSError, zipfile.BadZipFile) as exc:
            return fail(f"candidate is not a readable nested zip: {exc}")
        try:
            vj = json.loads(data)
        except (ValueError, UnicodeDecodeError) as exc:
            return fail(f"inner version.json is not JSON: {exc}")

        if not safe_segment(vj.get("id")):
            return fail("inner id is missing/unsafe as a single path segment")
        main_class = vj.get("mainClass")
        if not isinstance(main_class, str) or not main_class or any(ch.isspace() for ch in main_class):
            return fail("inner mainClass is missing/invalid")
        java = vj.get("javaVersion")
        if not isinstance(java, dict) or not isinstance(java.get("majorVersion"), int) or java["majorVersion"] <= 0:
            return fail("inner javaVersion.majorVersion is missing/invalid")

        err = descriptor(vj.get("downloads", {}).get("client"), "downloads.client")
        if err:
            return fail(err)
        asset = vj.get("assetIndex")
        err = descriptor(asset, "assetIndex")
        if err:
            return fail(err)
        embedded_mc = asset.get("id")
        if not safe_segment(embedded_mc):
            return fail("assetIndex.id is missing/unsafe")
        if mc and embedded_mc != mc:
            return fail(f"minecraft mismatch: index={mc} embedded={embedded_mc}")

        libs = vj.get("libraries")
        if not isinstance(libs, list) or not libs:
            return fail("inner libraries is empty")
        forge = None
        artifact_count = 0
        for item in libs:
            if not isinstance(item, dict):
                return fail("library entry is not an object")
            name = item.get("name")
            if not isinstance(name, str) or ":" not in name or "/" in name or "\\" in name:
                return fail(f"invalid library name: {name!r}")
            parts = name.split(":")
            if len(parts) < 3 or any(not p for p in parts):
                return fail(f"library name is not a Maven coordinate: {name}")
            if parts[:3] == ["net.minecraftforge", "forge", parts[2]] and forge is None:
                forge = parts[2]
            downloads = item.get("downloads")
            if not isinstance(downloads, dict):
                return fail(f"library has no downloads object: {name}")
            artifact = downloads.get("artifact")
            classifiers = downloads.get("classifiers")
            if isinstance(artifact, dict):
                err = descriptor(artifact, f"library {name} artifact")
                if err:
                    return fail(err)
                path = artifact.get("path")
                if path is not None and not safe_relative(path):
                    return fail(f"library artifact path is unsafe: {name}")
                artifact_count += 1
            elif not isinstance(classifiers, dict) or not classifiers:
                return fail(f"library has neither artifact nor classifiers: {name}")
        if artifact_count == 0:
            return fail("no downloadable library artifacts")

        args = vj.get("arguments")
        if args is not None:
            if not isinstance(args, dict):
                return fail("arguments is not an object")
            for key in ("jvm", "game"):
                if key in args and not isinstance(args[key], list):
                    return fail(f"arguments.{key} is not an array")

        print("inner id:", vj["id"])
        print("mainClass:", main_class)
        print("javaVersion:", java.get("majorVersion"))
        print("minecraft:", embedded_mc)
        print("libraries:", len(libs), "artifact descriptors:", artifact_count)
        print("forge coordinate:", forge or "(none; self-described id)")
        print("PASS: fixture metadata is structurally consistent")
        print("NOTE: static fixture probe only; no ObjC/Foundation/UnzipKit/runtime execution.")
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
