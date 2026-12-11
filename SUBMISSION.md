# Long Tail Pulse, submission draft for Analytics, Data and Media track

Title: Long Tail Pulse

Description draft:

Long tail Solana tokens move fast and most dashboards answer with more
charts. Long Tail Pulse turns CoinGecko onchain data into a daily report a
human can read in one minute. It watches trending pools and brand new pools
on Solana, dedupes by token mint, and computes the pulse: how much money
moved in 24 hours, whether buyers or sellers were in control, how many
tokens are green, how concentrated volume is in the top names, which pools
traded many times their own liquidity, and how many pools launched today.

A live run on 2026-12-12 watched 39 unique tokens. $37.85M traded against
$5.25M of liquidity. Buyers made 56% of 810758 trades. 23 of 39 tokens were
green. The top 3 tokens took 61% of all volume. The median pool held only
$4.1K, and the hottest pool traded 226 times its own liquidity. Those six
sentences tell the whole story of the day, and the tool writes them itself
from the data.

Every token in the dashboard links to its mint on Solscan for verification
on Solana mainnet. Output is a plain words text report, a JSON file with
every computed number, and an HTML dashboard. Python standard library only,
runs offline from saved snapshots or live with a CoinGecko key. Read only,
no wallet, no signing, no trades, not financial advice.

This is a separate project from my other Long Tail entries. Scout selects
candidates, Risk Desk sizes positions, Pulse reports what the whole long
tail did today.

Links to fill at submit time:
- GitHub repo: https://github.com/commandku/long-tail-pulse
- Demo video: https://x.com/0xGracetyn/status/2131513900017537051
- Screenshots: docs folder, 2 to 4 images

Media outputs added: thread.txt ready to post, docs/pulse_card.png share
card generated from the same live numbers.
