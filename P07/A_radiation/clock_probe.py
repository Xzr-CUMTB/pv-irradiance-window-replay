"""Check one official Parquet counterpart for independent UTC clock metadata."""
from io import BytesIO
import json

import pandas as pd
from acquire import RAW, digest


def offline():
    expected=RAW/"metadata/pvdaq4_clock_20210708.parquet"
    if not expected.exists():
        return {"status":"UTC_METADATA_UNAVAILABLE"}
    buf=expected.read_bytes()
    table=pd.read_parquet(BytesIO(buf))
    result = dict(status="downloaded_and_parsed",sha256=digest(buf),
                  bytes=len(buf),rows=len(table),fields=table.columns.tolist(),
                  contains_utc_field="utc_measured_on" in table)
    if {"measured_on","utc_measured_on"} <= set(table.columns):
        local=pd.to_datetime(table["measured_on"]).dt.tz_localize(None)
        utc=pd.to_datetime(table["utc_measured_on"],utc=True).dt.tz_localize(None)
        offsets = (utc-local).dt.total_seconds()/3600
        result["provider_utc_offset_counts_hours"]={str(k):int(v) for k,v in offsets.value_counts().to_dict().items()}
        csv=RAW/"minute/PVDAQ_4/system_4__date_2021_07_08.csv"
        narrow=pd.read_csv(csv,usecols=["measured_on","poa_irradiance__313"])
        narrow["measured_on"]=pd.to_datetime(narrow.measured_on)
        channel=table.loc[table.metric_id.eq(313),["measured_on","value"]]
        joint=narrow.merge(channel,how="inner",validate="one_to_one",on="measured_on")
        result["channel_313_matches"] = len(joint)
        result["channel_313_absolute_max_difference_Wm2"]=(joint.value-joint["poa_irradiance__313"]).abs().max()
    return result


if __name__ == "__main__":
    print(json.dumps(offline(), indent=2))
