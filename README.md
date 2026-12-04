# news-image-20261204

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/lince00/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/lince00/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

A program that draws, in code only, a one-page newspaper front page summing up Friday 4 December 2026's world news, and writes it to `/output/entry.png`.

- Masthead: **THE WORLD TODAY — Friday 4 December 2026**
- 12 featured stories with headline + summary, all real news of Friday 4 December 2026 (Kim heads home as his Beijing state visit ends, the Senate grills Nvidia chief Jensen Huang over China, India passes landmark bills to redraw the electoral map, Trump opens the TSMC plant in Arizona, the strongest El Nino on record is set to peak, the UAE quits the Sudan peace group, the UN seeks $2.8bn to fight hunger, a quake shakes central Turkey, Eisenkot is back in his bid to oust Netanyahu, Russia summons Western envoys, Gukesh draws game seven in Geneva, an AI proof of Riemann stirs a prize row)
- A numbered world map marking where the news happened (12 numbered locations)
- `ALSO ON FRIDAY`: 23 more real stories, numbered 13–35
- Sources: Reuters, AP, BBC, AFP, Al Jazeera, The Hindu, Washington Post, ESPN.

35 real stories in total. No network, no clock, no randomness: running `main.py` twice writes byte-identical PNG output. Python 3.13 standard library only. MIT licensed.

Stories that were checked and deliberately left out because they are not 4 December news: Kim Jong Un arrived in Beijing on 1 December (what is used here is his return home on Friday 4 December, reported by Reuters that day); the Myanmar bus crash, the West Bank church fires and the UN Lebanon report date to 1–3 December; the Aleutian M7.5 quake was 30 November and the Mexico M6.8 quake 1 December.

## Run it

```sh
python3 main.py            # writes /output/entry.png (1024x1024, < 1 MiB)
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## Verification

- Two runs write byte-identical output (sha256 `4b4218ea8ad94800bcc0be4d463851d54b6df5e9a474f515ef49f69edaa0e7bf`)
- PNG 1024x1024, 30,336 bytes (limit 1,048,576)
- All 12 featured headlines fit in two lines and all summaries in two lines; all 23 "also" items fit on one line (checked by the program's own overflow guards and by viewing the rendered PNG)
