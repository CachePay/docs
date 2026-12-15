"""Generate the per-group class diagrams (class-diagram-1..4.puml) from class-diagram.puml.

The full diagram stays the single source of truth. Each part shows its own classes in full,
the classes it connects to as name-only boxes, and every association between them.
BaseEntity is drawn in part 1 only; the legend of every part states the inheritance.
Classes used by the first release are marked with the <<MVP>> stereotype and a white fill.
Run:  python split_class_diagram.py   then render the four .puml files with PlantUML.
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
src = (HERE / "class-diagram.puml").read_text(encoding="utf8").replace("\r\n", "\n")

MVP = {"User", "Account", "Category", "Transaction", "Location", "Receipt", "ReceiptItem",
       "VendorRule", "CashAudit", "Budget", "Subscription"}

PARTS = [
    ("1", "Core and Transaction Capture",
     ["User", "Account", "Category", "Transaction", "Location", "Receipt", "ReceiptItem",
      "VendorRule", "CashAudit", "ImportBatch"]),
    ("2", "Budgets, Recurring Payments and Goals",
     ["Budget", "Subscription", "SubscriptionPriceChange", "Bill", "TransactionShare",
      "SavingsGoal", "GoalContribution", "GoalMilestone"]),
    ("3", "Household, Notifications and Flags",
     ["Household", "HouseholdMember", "Invitation", "Notification", "NotificationPreference",
      "NotificationTypeSetting", "TransactionFlag"]),
    ("4", "Card Debts and AI",
     ["InstallmentPlan", "DebtPayoffPlan", "DebtPayoffStep", "AiConversation", "AiMessage",
      "AiActionCard", "AiReportSummary"]),
]

base = re.search(r"^  abstract class BaseEntity \{\n.*?^  end note\n", src, re.S | re.M).group(0)

# class blocks: "  class Name <<...>> {\n ... \n  }"
blocks = {}
for m in re.finditer(r"^  class (\w+)([^{\n]*)\{\n(.*?)^  \}\n", src, re.S | re.M):
    blocks[m.group(1)] = (m.group(2).strip(), m.group(3))

rel_re = re.compile(r'^(\w+) "([^"]+)" (\S+) "([^"]+)" (\w+) : (.+)$', re.M)
rels = rel_re.findall(src)

all_parts = [c for _, _, cs in PARTS for c in cs]
missing = set(blocks) - set(all_parts)
assert not missing, f"classes not assigned to a part: {missing}"


def stereo(name, extra):
    s = extra
    if name in MVP:
        s = (s + " <<MVP>>").strip()
    return s


part_of = {c: i for i, (_, _, cs) in enumerate(PARTS) for c in cs}

for idx, (num, title, own) in enumerate(PARTS):
    own_set = set(own)
    # a relation between two parts is drawn once, in the later part
    mine = [r for r in rels if max(part_of[r[0]], part_of[r[4]]) == idx]
    ctx = []
    for a, _, _, _, b, _ in mine:
        for c in (a, b):
            if c not in own_set and c not in ctx:
                ctx.append(c)
    out = [f"@startuml class-diagram-{num}", "!include ../style.iuml", "hide empty members",
           "set separator none", "skinparam nodesep 30", "skinparam ranksep 35",
           "skinparam class {", "  BackgroundColor<<MVP>> #FFFFFF", "}",
           f"title Class Diagram (Part {num}: {title})", ""]
    if num == "1":
        out += [line[2:] for line in base.rstrip("\n").split("\n")]
        out.append("")
    for c in own:
        st, body = blocks[c]
        out.append(f"class {c} {stereo(c, st)} {{".replace("  ", " "))
        out.extend(line[2:] if line.startswith("  ") else line for line in body.rstrip("\n").split("\n"))
        out.append("}")
    if ctx:
        out.append("")
        out.append("' classes detailed in another part (name only)")
        for c in ctx:
            out.append(f"class {c} {stereo(c, '')}".rstrip())
    out.append("")
    for a, ma, arrow, mb, b, label in mine:
        arrow = re.sub(r"-(up|down|left|right)-", "-", arrow)
        out.append(f'{a} "{ma}" {arrow} "{mb}" {b} : {label}')
    out += ["", "legend bottom left",
            "  <b><<MVP>></b> (white) = used by the first release.  Name-only boxes are detailed in another part.",
            "  <b>--></b> association    <b>*--</b> composition    <<ISoftDeletable>> = soft delete (IsDeleted, DeletedAtUtc)",
            "  Every class except NotificationPreference inherits Id from BaseEntity (part 1); the arrows are omitted.",
            "endlegend", "@enduml", ""]
    (HERE / f"class-diagram-{num}.puml").write_text("\n".join(out), encoding="utf8")
    print("wrote part", num, "own", len(own), "context", len(ctx))
