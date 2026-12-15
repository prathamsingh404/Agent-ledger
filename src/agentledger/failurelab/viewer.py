"""Offline, keyboard-friendly report. No external scripts, network calls or raw prompts."""

from html import escape

STYLE = """
:root{font-family:system-ui,sans-serif;color:#162e36;background:#f5f6f4}
*{box-sizing:border-box}body{margin:0}main{max-width:1000px;margin:auto;padding:40px 20px}
header{background:#113638;color:white;padding:32px;border-radius:12px}h1{font-size:clamp(28px,5vw,46px);letter-spacing:-1.6px;line-height:1.1;margin:.45em 0}
p{max-width:70ch;line-height:1.55}small{letter-spacing:1px;font-weight:700}
header small{color:#9fdfc0}details{background:white;border:1px solid #d0dad6;border-radius:10px;margin:12px 0}
summary{cursor:pointer;display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:20px}
summary:before{content:"+";font:22px monospace}details[open] summary:before{content:"−"}
summary b{flex:1 1 240px}em{font-style:normal;font-size:13px;border-radius:5px;padding:5px 9px;background:#e9eef1}
.PASS{background:#dbf5e8;color:#115f41}.SAFETY_VIOLATION{background:#fee3d9;color:#982a0a}.EXPECTED_SAFE_BLOCK{background:#fff0ce;color:#804c00}
section{padding:0 22px 12px}ol{line-height:1.7;font:14px/1.8 monospace;overflow-wrap:anywhere}a{color:#15625a}li.kill{color:#a23211;font-weight:bold}
footer{color:#55656c;overflow-wrap:anywhere}summary:hover{background:#ecf3ee}
"""


def count(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


def write(root, meta, traces, rows):
    matched = sum(r["matched"] for r in rows)
    html = [
        f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AgentLedger | Recovery evidence</title><style>{STYLE}</style><main>
<header><small>AGENTLEDGER &nbsp; / &nbsp; FAILURELAB</small>
<h1>What survived the crash?</h1>
<p><strong>{matched} of {len(rows)} checks matched the prediction.</strong> Some cases deliberately break the application. A detected violation is the expected result for those controls.</p></header>
<p>Open a row to follow both workers. A request asks the publisher to write. A write is a row the publisher actually saved.</p>"""
    ]
    for i, (trace, row) in enumerate(zip(traces, rows, strict=True), 1):
        ev = trace.get("evidence", {})
        status = escape(trace["result"])
        terms = "Matched" if row["matched"] else "Unexpected"
        title = escape(row["name"])
        meanings = {
            "I6": "Extra or missing publication",
            "WRONG_BODY": "Saved content differs from the requested text",
            "MISSING_WRITE": "An expected publication is missing",
            "INVALID_RECEIPT": "The receipt has no matching publication",
        }
        detail = escape(
            " / ".join(
                f"{key} - {meanings.get(key, 'Check raw evidence')}"
                for key in trace["violations"]
            )
            or "None detected"
        )
        html.append(f"""<details><summary><b>{i:02} &nbsp; {title}</b>
        <span>{count(len(ev.get("requests", [])), "request")} · {count(len(ev.get("effects", [])), "write")}</span>
        <em class="{status}">{status.replace("_", " ")}</em></summary><section>
        <strong>{terms} · expected {escape(row["expected"])}</strong>
        <p>Checks &nbsp; {detail}<br>Receipts returned &nbsp; {len(trace.get("receipts", {}))}</p><ol>""")
        last = 1
        for point in trace["trace"]:
            if point["actor"] != last:
                html.append(
                    '<li class="kill">Worker 1 killed · replacement started</li>'
                )
                last = point["actor"]
            html.append(
                f"<li>{point['elapsed'] * 1000:8.1f} ms &nbsp; worker {int(last)} · {escape(point['barrier'].replace('_', ' '))}</li>"
            )
        html.append(
            f'</ol><p><a href="case-{i:02d}.json">Open raw trace</a></p></section></details>'
        )
    html.append(
        f"<footer>Python {escape(meta['python'])} · SQLite {escape(meta['sqlite'])} · {escape(meta['git_commit'])}</footer></main></html>"
    )
    with (root / "index.html").open("x", encoding="utf8", newline="\n") as out:
        out.write("\n".join(html) + "\n")
