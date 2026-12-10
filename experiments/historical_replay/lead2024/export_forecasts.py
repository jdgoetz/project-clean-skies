"""Export scored GFS grid points for both lead times and validate all benchmark-file schemas."""
from pathlib import Path
import hashlib
import json
import joblib
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from evaluate_lead import MODEL, OUT, BENCH, dates, forecast, LAT, LON

def main():
    model=joblib.load(MODEL)
    locations=np.column_stack([LAT,LON])
    results=pd.read_csv(OUT/"paired_daily_results.csv").set_index("date")
    path=OUT/"forecast_grids.parquet"
    writer=None
    for date in dates:
        name=date.strftime("%Y%m%d")+".npz"
        valid=date+pd.Timedelta(hours=18)
        row=results.loc[str(date.date())]
        grid=pd.DataFrame({"valid_utc":valid,"latitude":LAT.astype("int8"),"longitude":LON.astype("int16"),"flight_level":np.int16(340)})
        for hours,base,stamp in [(6,"cb2024",row.six_hour_weather_archive_utc),(1,"lead2024",row.archive_timestamp)]:
            with np.load(Path(base)/"cache"/"gfs"/name) as weather:
                when=pd.Timestamp(str(weather["archive_time"]))
                assert when==pd.Timestamp(stamp) and when<=valid-pd.Timedelta(hours=hours)
                grid[f"score_{hours}h"]=forecast(valid,weather,model)(locations)
                grid[f"gfs_cycle_{hours}h"]=np.int8(weather["cycle"])
        table=pa.Table.from_pandas(grid,preserve_index=False)
        if writer is None:
            writer=pq.ParquetWriter(path,table.schema,compression="zstd")
        writer.write_table(table)
    writer.close()
    assert pq.read_metadata(path).num_rows==366*2232
    audit={}
    for src in sorted(f for f in BENCH.glob("*region") if f.is_dir()):
        schemas=set()
        attrs=set()
        for fname in src.glob("*.pq"):
            m=pq.read_metadata(fname);schemas.add(tuple(m.schema.names));attrs.update(k.decode() for k in (m.metadata or {}))
        assert len(schemas)==1
        audit[src.name]={"shards":len(list(src.glob("*.pq"))),"columns":list(next(iter(schemas))),"footer_keys":sorted(attrs)}
    (OUT/"provider_timing_audit.json").write_text(json.dumps(audit,indent=2))
if __name__=="__main__":
    main()
