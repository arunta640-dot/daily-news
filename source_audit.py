import json,money
m=money.build_money();print("LIVE",json.dumps(m,ensure_ascii=False));print("LIVE",money.notification_text(m).replace("\n"," | "))
open("source_audit.json","w").write("{}");open("source_audit.md","w").write("t\n")
# Wed Dec 30 21:34:53 +03 2026
