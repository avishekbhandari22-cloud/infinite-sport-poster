import datetime as dt, sys
import standings_post as sp
import fixtures as fx
now = dt.datetime.now(dt.timezone.utc)
for k in range(-4, 4):
    day = (now + dt.timedelta(days=k)).strftime("%Y%m%d")
    for ev in sp.http_json(sp.ESPN_SB.format(lg="esp.1", d=day)).get("events", []):
        c = ev["competitions"][0]
        print(day, ev["date"], c["status"]["type"]["state"], [(x["homeAway"], x["team"]["displayName"], x.get("score")) for x in c["competitors"]])
print("ROUND:")
for m in fx.progress_round("esp.1", now):
    print(m["t"], m["h"], m["score"], m["a"])
