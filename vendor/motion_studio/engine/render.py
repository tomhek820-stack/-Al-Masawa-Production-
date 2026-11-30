import json, math, os, shutil, subprocess, sys, time
from pathlib import Path
from .project import Project, ROOT, FORMATS, ProjectError

CHROME_ARGS = ["--no-sandbox", "--font-render-hinting=none", "--force-color-profile=srgb", "--allow-file-access-from-files", "--disable-gpu"]
RUNTIME = (ROOT / "runtime" / "index.html").resolve().as_uri()

def open_page(pw, inp, scale=1.0):
    W, H = FORMATS[inp["storyboard"].get("meta", {}).get("format", "9:16")]
    b = pw.chromium.launch(args=CHROME_ARGS)
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=scale)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("window.__INPUT__=" + json.dumps(inp, ensure_ascii=False) + ";")
    pg.goto(RUNTIME)
    pg.wait_for_function("window.seek!==undefined", timeout=15000) if not errs else None
    if errs:
        b.close()
        raise ProjectError("خطأ في تشغيل المشغّل:\n  " + "\n  ".join(errs))
    pg.evaluate("window.__ready")
    be = pg.evaluate("window.__errors")
    if be:
        b.close()
        raise ProjectError("أخطاء في السيناريو:\n  - " + "\n  - ".join(be))
    return b, pg

def _lint_samples(scene):
    """Return unique, in-bounds sample times for one scene."""
    candidates = sorted((
        min(scene["end"] - 0.1, scene["start"] + 0.9),
        max(scene["start"] + 0.1, scene["end"] - 0.35),
    ))
    samples = []
    for sample in candidates:
        if not scene["start"] < sample < scene["end"]:
            continue
        # Float arithmetic can represent the same instant with tiny differences.
        if samples and math.isclose(sample, samples[-1], rel_tol=0.0, abs_tol=1e-9):
            continue
        samples.append(sample)
    return samples


def _visual_lint_report(worker_results):
    """Aggregate actual sampled timestamps and issues from all render workers."""
    issues = [issue for result in worker_results for issue in result["visual_lint"]]
    return {
        "status": "passed" if not issues else "review_required",
        "samples_checked": sum(result["samples_checked"] for result in worker_results),
        "issue_count": len(issues),
        "issues": issues,
    }


def _worker(args):
    inp, scale, frames, outdir, fps, q = args
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b, pg = open_page(pw, inp, scale)
        for i in frames:
            pg.evaluate(f"seek({i / fps:.5f})")
            pg.screenshot(path=f"{outdir}/f{i:05d}.jpg", type="jpeg", quality=92)
        lint = []
        samples_checked = 0
        for scene in pg.evaluate("window.__scenes()"):
            for sample in _lint_samples(scene):
                samples_checked += 1
                lint.extend(pg.evaluate("(t) => window.__lint(t)", sample))
        errs = pg.evaluate("window.__errors")
        b.close()
        if errs:
            raise RuntimeError("أخطاء تشغيل أثناء الرندر:\n  - " + "\n  - ".join(errs))
    return {"frames": len(frames), "visual_lint": lint, "samples_checked": samples_checked}

def render(project, out=None, scale=1.0, workers=1, keep_frames=False, limit=None):
    p = Project(project)
    inp = p.runtime_input()
    fps = p.fps
    n = math.ceil(inp["duration"] * fps)
    if limit:
        n = min(n, int(limit * fps))
    outdir = p.build / "frames"
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    out = Path(out) if out else p.build / "video.mp4"
    t0 = time.time()
    chunks = [list(range(w, n, workers)) for w in range(workers)]
    chunks = [c for c in chunks if c]
    if len(chunks) == 1:
        worker_results = [_worker((inp, scale, chunks[0], str(outdir), fps, None))]
    else:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(len(chunks)) as pool:
            worker_results = pool.map(_worker, [(inp, scale, c, str(outdir), fps, None) for c in chunks])
    lint_report = _visual_lint_report(worker_results)
    lint_issues = lint_report["issues"]
    (p.build / "visual-lint.json").write_text(json.dumps(lint_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    critical = [issue for issue in lint_issues if issue.get("issue") in {"خارج حدود الإطار", "يتداخل مع الترجمة", "يتداخل مع العنوان"}]
    if critical:
        raise RuntimeError("Visual lint rejected scene layout: " + json.dumps(critical[:12], ensure_ascii=False))
    got = len(list(outdir.glob("f*.jpg")))
    if got != n:
        raise RuntimeError(f"عدد الإطارات المنتجة {got} ≠ المتوقع {n}")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(fps), "-i", f"{outdir}/f%05d.jpg"]
    if p.audio:
        cmd += ["-i", str(p.audio)]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
    if p.audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    if not keep_frames:
        shutil.rmtree(outdir)
    return {"video": str(out), "frames": n, "seconds": round(time.time() - t0, 1), "duration": inp["duration"]}
