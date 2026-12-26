# Pay Day Mela

> **Which pay plan is fairest to delivery riders?** A daily minimum gives 54% fewer bad-pay days for the same total cost.

**Give delivery riders 54% fewer bad-pay days, for the same total cost.** This tool tests ways to pay riders on real working days, before anyone's pay changes.

**[Walk into the fair](https://harshpaswanpro.github.io/pay-day-mela/)**

![Tour of the fair](assets/tour.gif)

## The problem

Most riders are paid for each delivery. On a slow day they stay out just as long, burn petrol and go home with little. A few days like that in a row and the job stops being worth it. Extra bonuses sound like the answer, but they mostly reach riders who already had a good day.

So I asked: if a company cannot spend more, which pay plan leaves the fewest hard days? A **hard day** leaves a rider under Rs 368 after petrol, which is 60% of a typical day.

## What it found

I set each plan's rates on May to July so that all four cost exactly the same. Then I tested them on 28,691 later days, and in a second city.

| Plan | Hard days, later months | Hard days, second city | Cost, later | Pay of strongest quarter, later |
|---|---|---|---|---|
| Rs 40 a parcel | 24% | 21% | same | same |
| Rs 36.85 a parcel, bonuses at 15 and 25 parcels | 28% | 25% | -0.2% | +2.0% |
| Rs 33.04 a parcel and Rs 5 a km | 22% | 12% | -1.2% | -1.7% |
| **Rs 38.38 a parcel, at least Rs 450 for 8 hours** | **11%** | **15%** | -0.1% | -3.2% |

- **The daily minimum cut hard days by 54%** (likely range 50% to 57%), and by 31% in the second city (19% to 43%).
- **Bonuses made things worse** at the same cost.
- **Distance pay won in the second city**, but cost 4.8% more there. Riders in spread-out areas may need it.

![Hard days under each plan](assets/plans.png)

![A higher minimum costs strong riders more](assets/trade.png)

**Renting a scooter:** at Rs 1,800 a week, rent equals 729 km of petrol, and riders reached that in only 0.4% of weeks. In 51% of weeks, Rs 300 a day would have cost them less. A fleet owner would earn the same from Rs 381 a day.

## Use it

```
pip install -e .
mela compare later   # every plan on the later months
mela rider 189       # what one rider would earn
mela study           # set the rates again and run every test
mela report          # Excel workbook, charts and the page
```

Change the rates in `config.yml` to match your city. `reports/pay_plan_pack.xlsx` has five sheets:

| Sheet | Use |
|---|---|
| Plans | the comparison above |
| Riders | who gains and who loses, for 456 riders |
| Try rates | type in your own rates and see hard days and cost change |
| Scooter owner | rent, loan payment and commission for one scooter |
| Hub visits | a form for real rates collected on the ground |

## Limits

- **The rupee rates are my assumptions.** Replace them with real ones from hub visits first. Petrol is Rs 111 a litre at 45 km a litre.
- **These are parcel rounds in China, not food orders in Bengaluru.** Food riders make more, shorter trips.
- **The result depends on what counts as a hard day.** If the line is 70% of a typical day and not 60%, no plan I tried helps much: the best gives 6% fewer.
- **Riders may act differently.** If those on minimum pay delivered 20% fewer parcels, each parcel would cost 1.9% more. If everyone out for 6 hours stayed until 8, the cost would rise 1.0%.
- **Strong riders give up about 3%.** I refused any plan where they lost over 4% in the setting months.
- **It does not show that fewer riders quit.** The data has no record of why anyone left.

| Other settings | Fewer hard days |
|---|---|
| Petrol at half the cost | 61% |
| Petrol at double the cost | 43% |
| Hard day is under 50% of typical | 62% |
| Hard day is under 70% of typical | 6% |
| Minimum after 6 hours | 61% |
| Minimum after 10 hours | 38% |

## Data

[LaDe-D by Cainiao](https://huggingface.co/datasets/Cainiao-AI/LaDe-D), Apache 2.0: 59,768 working days of couriers in Chongqing and Yantai, 2022. See [data/README.md](data/README.md) for what I changed.

## Project map

| Path | What is there |
|---|---|
| `src/paymela` | rider days, pay plans, study, rent, workbook and page |
| `tests` | 29 tests, run on every push |
| `config.yml` | rates, months, limits |
| `docs/index.html` | the 3D page, one file, no libraries |

Built with AI assistance. Code is under the MIT licence.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
