#!/usr/bin/env python3
"""Long Tail Pulse: a daily data report on Solana long tail tokens.

Reads CoinGecko onchain pool data (trending pools plus new pools on Solana)
and turns it into a plain words market pulse: how much money moved, whether
buyers or sellers were in control, which tokens ran hottest, how new the
fresh pools are, and how concentrated the action was.

Read only. No wallet, no signing, no trades.
Data by CoinGecko API. Verify every token on Solscan before trusting it.
"""
import html
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fnum(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def load_pools(paths):
    pools = {}
    for p in paths:
        data = json.loads(Path(p).read_text())
        for item in data.get("data", []):
            a = item.get("attributes", {})
            rel = item.get("relationships", {})
            mint = rel.get("base_token", {}).get("data", {}).get("id", "")
            mint = mint.split("_", 1)[1] if "_" in mint else mint
            name = a.get("name", "?").split(" / ")[0]
            tx = a.get("transactions", {}).get("h24", {})
            pool = {
                "name": name,
                "mint": mint,
                "pool": a.get("address", ""),
                "price_usd": fnum(a.get("base_token_price_usd")),
                "fdv_usd": fnum(a.get("fdv_usd")),
                "liquidity_usd": fnum(a.get("reserve_in_usd")),
                "volume_h24": fnum(a.get("volume_usd", {}).get("h24")),
                "change_h1": fnum(a.get("price_change_percentage", {}).get("h1")),
                "change_h24": fnum(a.get("price_change_percentage", {}).get("h24")),
                "buys_h24": int(tx.get("buys", 0)),
                "sells_h24": int(tx.get("sells", 0)),
                "traders_h24": int(tx.get("unique_traders", 0)),
                "created_at": a.get("pool_created_at", ""),
                "dex": rel.get("dex", {}).get("data", {}).get("id", ""),
            }
            old = pools.get(mint)
            if old is None or pool["liquidity_usd"] > old["liquidity_usd"]:
                pools[mint] = pool
    return list(pools.values())


def age_hours(created, now):
    try:
        t = datetime.fromisoformat(created.replace("Z", "+00:00"))
        return max(0.0, (now - t).total_seconds() / 3600)
    except ValueError:
        return None


def money(v):
    if v >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if v >= 1_000:
        return f"${v/1_000:.1f}K"
    return f"${v:.0f}"


def build(pools, now):
    for p in pools:
        p["age_hours"] = age_hours(p["created_at"], now)
        p["vol_liq"] = p["volume_h24"] / p["liquidity_usd"] if p["liquidity_usd"] else 0
        p["buy_share"] = (
            p["buys_h24"] / (p["buys_h24"] + p["sells_h24"])
            if (p["buys_h24"] + p["sells_h24"]) else 0
        )
        p["solscan"] = f"https://solscan.io/token/{p['mint']}" if p["mint"] else ""

    total_vol = sum(p["volume_h24"] for p in pools)
    total_liq = sum(p["liquidity_usd"] for p in pools)
    buys = sum(p["buys_h24"] for p in pools)
    sells = sum(p["sells_h24"] for p in pools)
    traders = sum(p["traders_h24"] for p in pools)
    green = [p for p in pools if p["change_h24"] > 0]
    by_vol = sorted(pools, key=lambda p: p["volume_h24"], reverse=True)
    top3_share = sum(p["volume_h24"] for p in by_vol[:3]) / total_vol if total_vol else 0
    movers = sorted(pools, key=lambda p: p["change_h24"], reverse=True)
    hottest = sorted(pools, key=lambda p: p["vol_liq"], reverse=True)
    fresh = sorted(
        [p for p in pools if p["age_hours"] is not None],
        key=lambda p: p["age_hours"],
    )
    under_day = [p for p in fresh if p["age_hours"] < 24]
    buy_share = buys / (buys + sells) if (buys + sells) else 0

    if buy_share >= 0.55 and len(green) >= len(pools) / 2:
        mood = "buyers in control"
    elif buy_share <= 0.45:
        mood = "sellers in control"
    else:
        mood = "a tug of war"

    stats = {
        "generated_at": now.isoformat(),
        "tokens": len(pools),
        "total_volume_h24": round(total_vol, 2),
        "total_liquidity": round(total_liq, 2),
        "buys_h24": buys,
        "sells_h24": sells,
        "buy_share": round(buy_share, 4),
        "unique_traders_sum": traders,
        "green_tokens": len(green),
        "top3_volume_share": round(top3_share, 4),
        "median_liquidity": round(statistics.median([p["liquidity_usd"] for p in pools]), 2) if pools else 0,
        "pools_under_24h": len(under_day),
        "mood": mood,
    }
    return stats, by_vol, movers, hottest, fresh


def report_text(stats, by_vol, movers, hottest, fresh):
    lines = []
    lines.append("LONG TAIL PULSE, Solana long tail tokens, last 24 hours")
    lines.append(f"Data by CoinGecko API, generated {stats['generated_at'][:16]} UTC")
    lines.append("")
    lines.append(f"The pulse: {stats['mood']}.")
    lines.append(
        f"{stats['tokens']} tokens watched. {money(stats['total_volume_h24'])} traded in 24 hours "
        f"against {money(stats['total_liquidity'])} of liquidity. "
        f"Median pool holds {money(stats['median_liquidity'])}."
    )
    lines.append(
        f"Buyers made {stats['buy_share']*100:.0f}% of {stats['buys_h24']+stats['sells_h24']} trades. "
        f"{stats['green_tokens']} of {stats['tokens']} tokens are green on the day. "
        f"About {stats['unique_traders_sum']} trader seats were active across these pools."
    )
    lines.append(
        f"The top 3 tokens took {stats['top3_volume_share']*100:.0f}% of all volume, "
        f"so the action was {'concentrated in a few names' if stats['top3_volume_share'] > 0.5 else 'spread across many names'}."
    )
    lines.append("")
    lines.append("Where the money went:")
    for p in by_vol[:5]:
        lines.append(
            f"  {p['name']}: {money(p['volume_h24'])} volume, {money(p['liquidity_usd'])} liquidity, "
            f"{p['change_h24']:+.1f}% on the day, buyers {p['buy_share']*100:.0f}% of trades."
        )
    lines.append("")
    lines.append("Biggest movers:")
    for p in movers[:3]:
        lines.append(f"  {p['name']} {p['change_h24']:+.1f}% in 24h, {p['change_h1']:+.1f}% in the last hour.")
    for p in movers[-2:]:
        lines.append(f"  {p['name']} {p['change_h24']:+.1f}% in 24h, {p['change_h1']:+.1f}% in the last hour.")
    lines.append("")
    lines.append("Hottest pools, volume against liquidity:")
    for p in hottest[:3]:
        lines.append(
            f"  {p['name']} traded {p['vol_liq']:.1f} times its liquidity. "
            f"That is {'a frenzy, thin ice' if p['vol_liq'] > 10 else 'busy but not crazy'}."
        )
    lines.append("")
    lines.append(f"Fresh blood: {stats['pools_under_24h']} pools are under a day old.")
    for p in fresh[:3]:
        lines.append(
            f"  {p['name']} is {p['age_hours']:.1f} hours old on {p['dex']}, "
            f"{money(p['liquidity_usd'])} liquidity, {money(p['volume_h24'])} traded already."
        )
    lines.append("")
    lines.append("Read only report. Not financial advice. Verify every mint on Solscan.")
    return "\n".join(lines)


def dashboard_html(stats, pools, text):
    rows = ""
    for p in sorted(pools, key=lambda x: x["volume_h24"], reverse=True):
        cls = "up" if p["change_h24"] >= 0 else "down"
        rows += (
            f"<tr><td><a href='{p['solscan']}'>{html.escape(p['name'])}</a></td>"
            f"<td>{money(p['volume_h24'])}</td><td>{money(p['liquidity_usd'])}</td>"
            f"<td class='{cls}'>{p['change_h24']:+.1f}%</td>"
            f"<td>{p['buy_share']*100:.0f}%</td><td>{p['vol_liq']:.1f}x</td>"
            f"<td>{p['dex']}</td></tr>\n"
        )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Long Tail Pulse</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0b1020;color:#e8ecf8;margin:0;padding:32px}}
h1{{margin:0 0 4px}} .sub{{color:#9aa7c7;margin-bottom:24px}}
.cards{{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:24px}}
.card{{background:#151c33;border:1px solid #26325a;border-radius:14px;padding:16px 20px;min-width:160px}}
.card b{{font-size:26px;display:block}} .card span{{color:#9aa7c7;font-size:13px}}
table{{width:100%;border-collapse:collapse;background:#151c33;border-radius:14px;overflow:hidden}}
th,td{{padding:10px 14px;text-align:left;border-bottom:1px solid #26325a}}
th{{color:#9aa7c7;font-weight:600}} a{{color:#7cc4ff;text-decoration:none}}
.up{{color:#4ade80}} .down{{color:#f87171}}
pre{{background:#151c33;border:1px solid #26325a;border-radius:14px;padding:20px;white-space:pre-wrap;line-height:1.55}}
</style></head><body>
<h1>Long Tail Pulse</h1>
<div class="sub">Solana long tail tokens, last 24 hours. Data by CoinGecko API. Mood: <b>{stats['mood']}</b></div>
<div class="cards">
<div class="card"><b>{money(stats['total_volume_h24'])}</b><span>volume 24h</span></div>
<div class="card"><b>{money(stats['total_liquidity'])}</b><span>total liquidity</span></div>
<div class="card"><b>{stats['buy_share']*100:.0f}%</b><span>buyer share of trades</span></div>
<div class="card"><b>{stats['green_tokens']}/{stats['tokens']}</b><span>tokens green today</span></div>
<div class="card"><b>{stats['top3_volume_share']*100:.0f}%</b><span>volume in top 3 tokens</span></div>
<div class="card"><b>{stats['pools_under_24h']}</b><span>pools under a day old</span></div>
</div>
<pre>{html.escape(text)}</pre>
<h2>All watched tokens</h2>
<table><tr><th>Token</th><th>Volume 24h</th><th>Liquidity</th><th>Change 24h</th><th>Buyer share</th><th>Vol/Liq</th><th>DEX</th></tr>
{rows}</table>
<p class="sub">Read only. Not financial advice. Click a token to verify its mint on Solscan.</p>
</body></html>"""


def share_text(stats, by_vol, hottest):
    """A ready to post X thread and newsletter opener, plain words only."""
    top = by_vol[0] if by_vol else {"name": "?", "volume_h24": 0}
    hot = hottest[0] if hottest else {"name": "?", "vol_liq": 0}
    posts = [
        f"Solana long tail pulse, last 24 hours. {stats['mood'].capitalize()}. "
        f"{money(stats['total_volume_h24'])} traded across {stats['tokens']} tokens, "
        f"against {money(stats['total_liquidity'])} of liquidity. Data by CoinGecko API.",
        f"Buyers made {stats['buy_share']*100:.0f}% of trades and "
        f"{stats['green_tokens']} of {stats['tokens']} tokens are green. "
        f"But the top 3 tokens took {stats['top3_volume_share']*100:.0f}% of all volume. "
        "The action is concentrated, not broad.",
        f"Where the money went: {top['name']} led with {money(top['volume_h24'])} of volume. "
        f"Median pool holds only {money(stats['median_liquidity'])}. "
        "That is how thin the long tail really is.",
        f"Thin ice check: {hot['name']} traded {hot['vol_liq']:.0f} times its own liquidity. "
        f"And {stats['pools_under_24h']} pools are under a day old. "
        "Fresh blood keeps launching, most of it on very little liquidity.",
        "Long Tail Pulse writes this report itself from CoinGecko onchain data. "
        "Read only, not financial advice. Verify every mint on Solscan.",
    ]
    return "\n\n".join(f"{i+1}/{len(posts)} {post}" for i, post in enumerate(posts))


def share_card(stats, by_vol, path):
    """Optional 1200x675 share card for X and newsletters. Needs Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    img = Image.new("RGB", (1200, 675), (11, 16, 32))
    d = ImageDraw.Draw(img)
    def font(size, bold=False):
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)
    d.text((60, 48), "LONG TAIL PULSE", font=font(54, True), fill=(232, 236, 248))
    d.text((60, 118), "Solana long tail tokens, last 24 hours", font=font(28), fill=(154, 167, 199))
    d.text((60, 168), f"Mood: {stats['mood']}", font=font(34, True), fill=(74, 222, 128))
    cards = [
        (money(stats["total_volume_h24"]), "volume 24h"),
        (money(stats["total_liquidity"]), "total liquidity"),
        (f"{stats['buy_share']*100:.0f}%", "buyer share"),
        (f"{stats['green_tokens']}/{stats['tokens']}", "tokens green"),
        (f"{stats['top3_volume_share']*100:.0f}%", "volume in top 3"),
        (str(stats["pools_under_24h"]), "pools under a day"),
    ]
    for i, (value, label) in enumerate(cards):
        x = 60 + (i % 3) * 370
        y = 250 + (i // 3) * 150
        d.rounded_rectangle([x, y, x + 330, y + 120], radius=18, fill=(21, 28, 51), outline=(38, 50, 90), width=2)
        d.text((x + 24, y + 18), value, font=font(42, True), fill=(232, 236, 248))
        d.text((x + 24, y + 74), label, font=font(22), fill=(154, 167, 199))
    top = by_vol[0]["name"] if by_vol else "?"
    d.text((60, 590), f"Money leader: {top}   Median pool: {money(stats['median_liquidity'])}", font=font(26), fill=(232, 236, 248))
    d.text((60, 628), "Data by CoinGecko API. Read only, not financial advice.", font=font(22), fill=(154, 167, 199))
    img.save(path)
    return True


def volume_chart(stats, by_vol, path):
    """Optional chart showing how concentrated volume is. Needs Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    img = Image.new("RGB", (1200, 675), (11, 16, 32))
    d = ImageDraw.Draw(img)
    def font(size, bold=False):
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)
    d.text((60, 42), "WHERE THE MONEY WENT", font=font(44, True), fill=(232, 236, 248))
    d.text((60, 100), f"Top 3 tokens took {stats['top3_volume_share']*100:.0f}% of all volume", font=font(28), fill=(154, 167, 199))
    top = by_vol[:8]
    peak = max((x["volume_h24"] for x in top), default=1) or 1
    for i, token in enumerate(top):
        y = 160 + i * 56
        label = token["name"][:18]
        label_font = font(24, True)
        if not label.isascii():
            try:
                label_font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 24)
            except OSError:
                pass
        d.text((60, y), label, font=label_font, fill=(232, 236, 248))
        width = int(620 * token["volume_h24"] / peak)
        color = (74, 222, 128) if token["change_h24"] >= 0 else (248, 113, 113)
        d.rounded_rectangle([300, y + 2, 300 + max(width, 8), y + 34], radius=8, fill=color)
        d.text((940, y), money(token["volume_h24"]), font=font(24), fill=(232, 236, 248))
    d.text((60, 628), "Green means up on the day, red means down. Data by CoinGecko API.", font=font(22), fill=(154, 167, 199))
    img.save(path)
    return True


def main():
    paths = sys.argv[1:] or [str(HERE / "trending.json"), str(HERE / "new.json")]
    pools = load_pools(paths)
    now = datetime.now(timezone.utc)
    stats, by_vol, movers, hottest, fresh = build(pools, now)
    text = report_text(stats, by_vol, movers, hottest, fresh)
    (HERE / "report.txt").write_text(text)
    (HERE / "pulse.json").write_text(json.dumps({"stats": stats, "tokens": pools}, indent=2))
    (HERE / "index.html").write_text(dashboard_html(stats, pools, text))
    (HERE / "thread.txt").write_text(share_text(stats, by_vol, hottest))
    share_card(stats, by_vol, HERE / "docs" / "pulse_card.png")
    volume_chart(stats, by_vol, HERE / "docs" / "volume_chart.png")
    print(text)


if __name__ == "__main__":
    main()
