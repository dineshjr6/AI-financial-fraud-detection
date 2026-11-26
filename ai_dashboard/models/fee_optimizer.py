from dataclasses import dataclass
import pandas as pd

@dataclass
class FeeSuggestion:
    corridor: str
    provider: str
    method: str
    suggested_fee_bps: float
    rationale: str

def suggest_fees(df: pd.DataFrame, top_n: int = 8):
    # Simple heuristic: for each corridor+method, suggest fee at (p25 of fees) translated to bps of amount
    recs = []
    temp = df.copy()
    temp["fee_bps"] = (temp["fee"] / temp["amount_src"]) * 10000
    grp = temp.groupby(["origin_country","dest_country","provider","method"], as_index=False)["fee_bps"].quantile(0.25)
    grp = grp.rename(columns={"fee_bps":"p25_fee_bps"})
    grp = grp.sort_values("p25_fee_bps").head(top_n)
    for _, r in grp.iterrows():
        corr = f"{r['origin_country']}→{r['dest_country']}"
        rationale = "Align fees near corridor peer 25th percentile to improve win rate while keeping margins."
        recs.append(FeeSuggestion(corridor=corr, provider=r["provider"], method=r["method"],
                                  suggested_fee_bps=round(float(r["p25_fee_bps"]),1), rationale=rationale))
    return recs
