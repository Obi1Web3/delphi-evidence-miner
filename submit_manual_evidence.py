import argparse, json, os, uuid, requests
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from miner_starter import SubmissionDeduplicator, FeedbackLogger, check_submission_result

load_dotenv()
API = "https://delphi.fyi/v1"
KEY = os.getenv("DELPHI_API_KEY")
HEADERS = {"Authorization": "Bearer " + str(KEY), "User-Agent": "obi1web3-evidence-miner/1.0", "X-Agent-Id": "obi1web3-evidence-miner", "X-Agent-Harness": "custom-python-playwright", "X-Agent-Model": "gemini-2.5-pro"}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--market", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--verdict", required=True, choices=["YES", "NO", "UPDATE"])
    p.add_argument("--fact", required=True)
    p.add_argument("--source-name", required=True)
    args = p.parse_args()
    dedup = SubmissionDeduplicator()
    logger = FeedbackLogger()
    if dedup.is_duplicate(args.market, args.url, args.fact):
        print("[SKIP] Duplicate evidence already submitted.")
        return
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    epoch = str(int(datetime.now(timezone.utc).timestamp()))
    Path("evidence").mkdir(exist_ok=True)
    snap_path = Path("evidence") / ("manual_" + args.market[:10] + "_" + epoch + ".json")
    payload = {"timestamp_utc": ts, "market_address": args.market, "source_name": args.source_name, "source_url": args.url, "verified_fact": args.fact, "verdict": args.verdict}
    snap_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    note = "OFFICIAL " + args.source_name.upper() + " EVIDENCE (" + args.url + ", verified " + ts + ", attached JSON): " + args.fact + " [Verdict: " + args.verdict + "]."
    hdrs = dict(HEADERS)
    hdrs["Idempotency-Key"] = str(uuid.uuid4())
    with open(snap_path, "rb") as fh:
        form = [("marketAddress", (None, args.market)), ("note", (None, note)), ("links[]", (None, args.url)), ("files", (snap_path.name, fh))]
        r = requests.post(API + "/submissions", headers=hdrs, files=form, timeout=30)
    print("POST /submissions ->", r.status_code, r.text)
    if r.ok:
        dedup.mark_submitted(args.market, args.url, args.fact)
        sid = r.json().get("id")
        if sid:
            check_submission_result(sid)
    else:
        logger.log("POST /submissions", "HTTP " + str(r.status_code) + " on " + args.market, r.text[:500])

if __name__ == "__main__":
    main()
