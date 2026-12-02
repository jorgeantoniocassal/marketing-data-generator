"""
Fake (but realistic-ish) marketing data for the Improvado dashboard challenge.

One year of daily numbers for a made-up B2B SaaS company. I didn't want pure
random noise, so there are a few stories hidden in here on purpose. You'll see
them in apply_scenarios() and in the dashboard.

    python generate_marketing_data.py --summary
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COLS = [
    "Date", "Channel", "Data Source", "Campaign", "Ad Set", "Spend",
    "Impressions", "Clicks", "Video Views", "Conversions", "Conversion Value",
]

# the week the Bing tag "broke" lol
BING_OUTAGE = (pd.Timestamp("2025-09-08"), pd.Timestamp("2025-09-14"))


@dataclass(frozen=True)
class AdSet:
    channel: str
    source: str
    campaign: str
    ad_set: str
    daily_spend: float       # usd/day before noise
    cpm: float
    ctr: float
    cvr: float               # conversions per click
    value_per_conv: float    # pipeline $ per demo request
    video_view_rate: float = 0.0
    organic_impressions: int = 0   # only for organic, no spend there

    @property
    def is_organic(self) -> bool:
        return self.channel == "Organic"


# baselines roughly based on typical B2B numbers (search CPC ~$3-15, display CTR ~0.1%)
AD_SETS = [
    AdSet("Programmatic", "StackAdapt", "PRG_Prospecting_Native", "Lookalike_Tech_Buyers", 900, 9.0, 0.0012, 0.015, 500),
    AdSet("Programmatic", "StackAdapt", "PRG_Prospecting_Native", "Contextual_Analytics", 700, 9.5, 0.0010, 0.014, 500),
    AdSet("Programmatic", "Google Display & Video 360", "PRG_Brand_Video_YouTube", "In-Stream_US", 650, 14.0, 0.0018, 0.015, 550, 0.28),
    AdSet("Programmatic", "Google Display & Video 360", "PRG_Retargeting_Display", "Site_Visitors_30d", 350, 11.0, 0.0045, 0.030, 700),
    AdSet("Programmatic", "Amazon Ad Server (Sizmek)", "PRG_Awareness_Display", "Business_Publishers", 450, 8.0, 0.0011, 0.012, 500),
    AdSet("Programmatic", "Amazon Ad Server (Sizmek)", "PRG_Awareness_Display", "CTV_Video", 300, 22.0, 0.0006, 0.012, 500, 0.62),

    AdSet("Paid Search", "Google Search Ads 360", "SRCH_Brand_Exact", "Brand_Terms", 260, 255.0, 0.085, 0.120, 1000),
    AdSet("Paid Search", "Google Search Ads 360", "SRCH_NonBrand_Marketing_Analytics", "Marketing_Dashboard_KW", 520, 504.0, 0.042, 0.060, 900),
    AdSet("Paid Search", "Google Search Ads 360", "SRCH_NonBrand_Marketing_Analytics", "Data_Integration_KW", 430, 418.0, 0.038, 0.058, 900),
    AdSet("Paid Search", "Google Search Ads 360", "SRCH_Competitor", "Competitor_Names", 300, 450.0, 0.030, 0.040, 900),
    AdSet("Paid Search", "Bing Ads (Microsoft Advertising)", "SRCH_NonBrand_Marketing_Analytics", "Marketing_Dashboard_KW", 180, 252.0, 0.036, 0.050, 800),
    AdSet("Paid Search", "Bing Ads (Microsoft Advertising)", "SRCH_Brand_Exact", "Brand_Terms", 70, 200.0, 0.080, 0.110, 950),

    # linkedin is pricey but the ABM demos are worth way more
    AdSet("Paid Social", "LinkedIn Ads", "SOC_LI_ABM_Enterprise", "Target_Accounts_Tier1", 520, 65.0, 0.0065, 0.030, 1600),
    AdSet("Paid Social", "LinkedIn Ads", "SOC_LI_LeadGen_Demo", "Marketing_Ops_Titles", 420, 48.0, 0.0070, 0.075, 450),
    AdSet("Paid Social", "Facebook", "SOC_FB_Prospecting_Video", "Interest_Marketing_Pros", 480, 12.0, 0.0110, 0.012, 300, 0.35),
    AdSet("Paid Social", "Facebook", "SOC_FB_Retargeting", "Site_Visitors_30d", 220, 15.0, 0.0150, 0.035, 450),

    AdSet("Organic", "Google Analytics 4", "ORG_SEO_Blog", "Organic_Search", 0, 0, 0.032, 0.025, 700, organic_impressions=9000),
    AdSet("Organic", "LinkedIn Pages", "ORG_Social_Posts", "Company_Page", 0, 0, 0.009, 0.015, 600, organic_impressions=5000),
]


def weekday_factor(day):
    # nobody books B2B demos on a saturday
    return 0.72 if day.weekday() >= 5 else 1.0


def seasonality_factor(i):
    return 1 + 0.12 * np.sin(2 * np.pi * (i - 60) / 365)


def q4_push_factor(day):
    return 1.25 if day.month >= 10 else 1.0   # end-of-year "spend it or lose it"


def apply_scenarios(ad: AdSet, day, progress: float):
    """Where the stories live. Returns (spend multiplier, ctr, cvr)."""
    spend_mult, ctr, cvr = 1.0, ad.ctr, ad.cvr

    # stackadapt got +60% budget in H2... and the audience got tired of seeing us
    if ad.source == "StackAdapt" and day.month >= 7:
        spend_mult = 1.6
        cvr *= 0.75

    # august budget test on google non-brand (spoiler: it worked)
    if ad.campaign == "SRCH_NonBrand_Marketing_Analytics" and ad.source.startswith("Google") and day.month == 8:
        spend_mult = 1.5

    # same FB video all year. creative fatigue is real
    if ad.campaign == "SOC_FB_Prospecting_Video":
        ctr *= 1 - 0.55 * progress
        cvr *= 1 - 0.35 * progress

    return spend_mult, ctr, cvr


def is_tracking_outage(ad, day):
    return ad.source.startswith("Bing") and BING_OUTAGE[0] <= day <= BING_OUTAGE[1]


def simulate_day(ad: AdSet, day, i: int, n_days: int, rng) -> list:
    progress = i / (n_days - 1)   # 0 on jan 1, 1 on dec 31
    noise = rng.lognormal(0, 0.12)
    wk = weekday_factor(day)

    if ad.is_organic:
        ctr, cvr = ad.ctr, ad.cvr
        impressions = ad.organic_impressions * (1 + 0.9 * progress) * wk * noise
        spend = 0.0
    else:
        spend_mult, ctr, cvr = apply_scenarios(ad, day, progress)
        spend = ad.daily_spend * spend_mult * wk * seasonality_factor(i) * q4_push_factor(day) * noise
        impressions = spend / ad.cpm * 1000

    # poisson so clicks/conversions come out as whole numbers and bounce around like real ones
    clicks = rng.poisson(max(impressions * ctr * rng.lognormal(0, 0.08), 0))
    conversions = rng.poisson(max(clicks * cvr, 0))
    if is_tracking_outage(ad, day):
        conversions = 0   # clicks still come in, the pixel just isn't firing

    value = conversions * ad.value_per_conv * rng.lognormal(0, 0.15) if conversions else 0.0
    video_views = rng.poisson(impressions * ad.video_view_rate) if ad.video_view_rate else 0

    return [day.date(), ad.channel, ad.source, ad.campaign, ad.ad_set,
            round(spend, 2), int(round(impressions)), int(clicks),
            int(video_views), int(conversions), round(value, 2)]


def generate_dataset(start="2025-01-01", end="2025-12-31", seed=42, ad_sets=None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)   # fixed seed = same data every run
    dates = pd.date_range(start, end, freq="D")
    ad_sets = ad_sets or AD_SETS
    rows = [simulate_day(ad, d, i, len(dates), rng) for ad in ad_sets for i, d in enumerate(dates)]
    return pd.DataFrame(rows, columns=COLS)


def kpis(grouped) -> pd.DataFrame:
    out = grouped[["Spend", "Impressions", "Clicks", "Conversions", "Conversion Value"]].sum()
    if isinstance(out, pd.Series):
        out = out.to_frame().T
    out["CTR"] = out["Clicks"] / out["Impressions"]
    out["CPC"] = out["Spend"] / out["Clicks"]
    out["CPA"] = out["Spend"] / out["Conversions"].replace(0, np.nan)
    out["ROAS"] = out["Conversion Value"] / out["Spend"].replace(0, np.nan)
    return out


def print_summary(df):
    # quick sanity check that the stories actually show up in the numbers
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    pd.set_option("display.width", 160)

    print("\nby channel:")
    print(kpis(df.groupby("Channel")).round(3))
    print("\nby data source:")
    print(kpis(df.groupby("Data Source")).round(3))

    stack = df[df["Data Source"] == "StackAdapt"]
    half = np.where(pd.to_datetime(stack["Date"]).dt.month <= 6, "H1", "H2")
    print("\nstackadapt H1 vs H2:")
    print(kpis(stack.groupby(half))[["Spend", "Conversions", "CPA"]])

    fb = df[df["Campaign"] == "SOC_FB_Prospecting_Video"]
    print("\nFB prospecting by quarter:")
    print(kpis(fb.groupby(pd.to_datetime(fb["Date"]).dt.quarter))[["CTR", "CPA"]])

    dates = pd.to_datetime(df["Date"])
    bing = df[df["Data Source"].str.startswith("Bing") & dates.between(*BING_OUTAGE)]
    print(f"\nbing outage week: {bing['Clicks'].sum()} clicks, {bing['Conversions'].sum()} conversions (yep, broken)")


def main():
    p = argparse.ArgumentParser(description="Generate fake marketing data")
    p.add_argument("--start", default="2025-01-01")
    p.add_argument("--end", default="2025-12-31")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output", default="data/marketing_data.csv")
    p.add_argument("--summary", action="store_true", help="print KPI checks")
    args = p.parse_args()

    df = generate_dataset(args.start, args.end, args.seed)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"saved {len(df):,} rows -> {out}")

    if args.summary:
        print_summary(df)


if __name__ == "__main__":
    main()
