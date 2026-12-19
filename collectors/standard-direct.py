"""Direct standard dataset collector; no credentials or remote MCP dependency."""
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from time import monotonic

BASE = "https://www.data.go.kr/download/"
ID = "15013111"

def get(endpoint, params):
    url = BASE + endpoint + "?" + urlencode(params, doseq=True)
    start = monotonic()
    print(json.dumps({"method":"GET","url":url}, ensure_ascii=False), flush=True)
    try:
        with urlopen(Request(url, headers={"User-Agent":"Mozilla/5.0","Accept":"application/json","Referer":"https://www.data.go.kr/data/15013111/standard.do"}), timeout=60) as response:
            print(json.dumps({"status":response.status,"seconds":round(monotonic()-start,2)}), flush=True)
            return json.load(response)
    except Exception as exc:
        print(json.dumps({"exception":type(exc).__name__,"status":getattr(exc,"code",None),"reason":str(getattr(exc,"reason",exc)),"seconds":round(monotonic()-start,2)}), file=sys.stderr, flush=True)
        raise

def collect(output):
    doc = get("columList.json", {"pk":ID,"ext":"CSV"})
    codes = doc["tableVO"]["colNmList"]
    names = {c["columCode"]:c["columNm"] for c in doc["columList"]}
    total = int(doc["totalCount"])
    if total < 150 or not codes:
        raise ValueError("Incomplete metadata")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".part")
    count = 0
    try:
        with temp.open("w",encoding="utf-8-sig",newline="") as f:
            writer = csv.writer(f)
            writer.writerow([names[c] for c in codes])
            for page in range(1,(total+999)//1000+1):
                rows = get("standard.json", {"publicDataPk":ID,"totalCount":total,"svcTableNm":doc["tableVO"]["svcTableNm"],"perPage":1000,"page":page,"colNmList":codes})
                if not isinstance(rows,list) or not rows:
                    raise ValueError("Invalid or empty page")
                writer.writerows([[row.get(c) for c in codes] for row in rows])
                count += len(rows)
        if count != total:
            raise ValueError(f"Count mismatch: {count}/{total}")
        temp.replace(output)
        print(json.dumps({"rows":count,"output":str(output)}))
    finally:
        temp.unlink(missing_ok=True)

if __name__ == "__main__":
    collect(sys.argv[1])
