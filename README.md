# Long Tail Pulse

A daily data report on Solana long tail tokens, written in plain words.

Most long tail dashboards dump charts on you. Long Tail Pulse reads the
CoinGecko onchain data for trending pools and brand new pools on Solana and
answers the questions a human actually asks first. How much money moved
today. Were buyers or sellers in control. Where did the volume go. Which
pools are a frenzy on thin ice. How much fresh blood just launched.

One command produces three things: a readable text report, a JSON file with
every number, and a dashboard page. Every token links to its mint on
Solscan, so any number can be verified on Solana mainnet.

## Live run snapshot

From a real run on 2026-12-12 with CoinGecko onchain data:

- 39 unique tokens watched across trending and new pools
- $37.85M traded in 24 hours against $5.25M of liquidity
- Buyers made 56% of 810758 trades, mood: buyers in control
- 23 of 39 tokens green on the day
- Top 3 tokens took 61% of all volume, action concentrated in a few names
- Median pool holds only $4.1K, the long tail is really thin
- 24 pools under a day old
- Hottest pool traded 226 times its own liquidity

Demo video: https://x.com/0xGracetyn/status/2131513900017537051

## How it works

1. Fetch trending Solana pools and new Solana pools from the CoinGecko API.
2. Dedupe by token mint, keep the deepest pool per token.
3. Compute the pulse: total volume, total and median liquidity, buyer share
   of trades, green breadth, top 3 volume concentration, volume against
   liquidity heat, pool age.
4. Write the story in plain words, plus JSON and an HTML dashboard.

## Run it

Offline, from the saved snapshots in this repo:

```bash
python3 pulse.py
```

That writes `report.txt`, `pulse.json`, and `index.html`. Open `index.html`
in a browser for the dashboard.

Live, with your own CoinGecko key:

```bash
cp .env.example .env   # put your key in .env, never commit it
```

Fetch fresh pool data from the CoinGecko onchain endpoints for Solana
trending pools and new pools, save them as `trending.json` and `new.json`,
then run `python3 pulse.py` again.

Python 3 standard library only. No packages to install.

## How CoinGecko API is used

CoinGecko onchain data is the core of the product. Every number in the
report comes from CoinGecko pool attributes: 24 hour volume, reserve
liquidity, price change windows, buy and sell counts, unique traders, pool
creation time, and DEX. Without CoinGecko there is no pulse. Data
attribution is printed on the report and the dashboard.

## How Solana is used

The report covers Solana long tail tokens only. Each token carries its
Solana mint address and a Solscan link, so readers can verify the token and
its pool on Solana mainnet. The tool is read only: no wallet, no signing,
no trades.

## Safety

Read only analytics. Not financial advice. Long tail tokens can go to zero
in an hour, and this report says so when the numbers look like thin ice.

## Shareable outputs

![Long Tail Pulse share card](docs/pulse_card.png)

One run also writes `thread.txt`, a ready to post five part X thread and
newsletter opener in plain words, plus `docs/pulse_card.png`, a 1200x675
share card for X and newsletters. The card needs Pillow, the report,
thread, JSON and dashboard need only the Python standard library.


![Where the money went](docs/volume_chart.png)

## How the insight is computed

Every sentence in the report is computed, never hand written for a run.

1. Mood compares buyer share of trades with green breadth. Buyers in
   control needs at least 55 percent buyer share and at least half the
   tokens green. Sellers in control is 45 percent buyer share or less.
   Anything between is called a tug of war.
2. Concentration is the top 3 tokens share of total 24 hour volume.
   Above 50 percent the report says the action is concentrated in a few
   names, because a green headline can hide a narrow market.
3. Heat is volume divided by liquidity for each pool. Above 10 times the
   report calls it a frenzy on thin ice, because that much churn against
   that little depth means exits move price hard.
4. Thinness is median pool liquidity, not the average. A few deep pools
   cannot hide how small the typical long tail pool is.
5. Fresh blood counts pools created in the last 24 hours, with the three
   newest named, so launch spam is visible next to real volume.

## Limitations, stated plainly

Trending plus new pools is a sample of the long tail, not every Solana
token. Unique traders are summed across pools, so one person in three
pools counts three times, which is why the report says trader seats.
Volume and liquidity are CoinGecko pool attributes at fetch time and move
fast. The report describes what happened, it does not predict prices and
it is not financial advice.

## Tests

```bash
python3 -m unittest test_pulse.py
```

The tests cover dedupe by mint keeping the deepest pool, mood and
concentration math, thread posts staying inside 280 characters, and the
report naming thin ice when heat is extreme.
