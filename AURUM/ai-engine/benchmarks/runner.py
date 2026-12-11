
python AURUM/ai-engine/benchmarks/runner.py https://slather-slogan-childlike.ngrok-free.devimport json
import sys
import time
from pathlib import Path
import requests

ENGINE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE_DIR))

from intelligence.instruction_formatter import format_messages
from intelligence.prompt_manager import get_system_prompt
from intelligence.task_router import detect_task, load_profile
from benchmarks.evaluator import score_response


def run_benchmark(api_url: str, profile_name: str | None = None, limit: int | None = None):
    dataset_path = Path(__file__).resolve().parent / "dataset.json"
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    if limit:
        dataset = dataset[:limit]

    sys_prompt = get_system_prompt("v0.1")
    results = []

    for idx, item in enumerate(dataset, 1):
        task = profile_name or detect_task(item["prompt"])
        cfg = load_profile(task)
        messages = format_messages(sys_prompt, item["prompt"])
        print(f"[{idx}/{len(dataset)}] Running ({item['category']})...", flush=True)

        t0 = time.perf_counter()
        try:
            resp = requests.post(
                f"{api_url.rstrip('/')}/generate",
                json={
                    "messages": messages,
                    "max_new_tokens": cfg["max_tokens"],
                    "temperature": cfg["temperature"],
                    "top_p": cfg["top_p"],
                },
                headers={"ngrok-skip-browser-warning": "true"},
                timeout=120,
            )
            latency = time.perf_counter() - t0
            reply = resp.json().get("response", "") if resp.ok else f"HTTP {resp.status_code}"
        except Exception as e:
            latency = time.perf_counter() - t0
            reply = f"ERR: {e}"

        res = score_response(item, reply, latency)
        results.append(res)
        print(f"   -> {res['latency_s']}s | score={res['keyword_score']} | chars={res['chars']}", flush=True)

    avg_score = sum(r["keyword_score"] for r in results) / max(len(results), 1)
    avg_latency = sum(r["latency_s"] for r in results) / max(len(results), 1)

    summary = {
        "profile": profile_name or "auto-routed",
        "total_cases": len(results),
        "avg_keyword_score": round(avg_score, 3),
        "avg_latency_s": round(avg_latency, 3),
        "results": results,
    }

    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"bench_{summary['profile']}_{int(time.time())}.json"
    out_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Benchmark saved to {out_file} | Score: {summary['avg_keyword_score']} | Avg Latency: {summary['avg_latency_s']}s")
    return summary


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "https://slather-slogan-childlike.ngrok-free.dev"
    run_benchmark(url, limit=5)
