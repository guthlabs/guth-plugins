"""Render a readable notebook page without changing the underlying evidence."""

from pathlib import Path
from urllib.parse import quote
import json
import os


def machine_and_models(card):
    models = card.get("models") or {}
    env = card.get("environment") or {}
    device = env.get("execution_machine") or models.get("device")
    info = [str(x) for x in (device, env.get("chip"), env.get("memory"), env.get("runtime")) if x]
    result = [f"**Machine** · {' · '.join(info) or 'Execution machine unrecorded'}"]
    names = []
    for label, keys in (("Model", ("base", "model")), ("Controller", ("actor",)),
                        ("Compared", ("evaluands",)), ("Teacher", ("teachers","teacher")),
                        ("Judge", ("judges","judge"))):
        value = next((models[k] for k in keys if models.get(k)), None)
        if value:
            names.append(f"**{label}** · " + (", ".join(map(str,value)) if isinstance(value,list) else str(value)))
    if models.get("precision"):
        names.append(f"**Precision and adapter** · {models['precision']}")
    return result + (names or ["**Model** · Unrecorded"])


def brief_result(card, journal):
    if card.get("summary"):
        return card["summary"]
    highlights = journal / "highlights.json"
    if highlights.is_file():
        text = json.loads(highlights.read_bytes()).get(card["run_id"])
        if text:
            return text
    counts = card.get("counts") or {}
    if "machine_scored" in counts and "machine_accepted" in counts:
        return f"The batch scored {counts['machine_scored']} cases. {counts['machine_accepted']} passed its automatic checks."
    return card.get("failure") or card.get("change") or card.get("provenance",{}).get("reported_state") or "No outcome recorded."


def value_rows(value, label=""):
    if isinstance(value, dict) and value:
        for key, item in value.items():
            field = key.replace("_", " ")
            yield from value_rows(item, f"{label} / {field}" if label else field)
    elif isinstance(value, list) and value:
        for index, item in enumerate(value, 1):
            yield from value_rows(item, f"{label} {index}".strip())
    else:
        text = "Unrecorded" if value is None or value == {} or value == [] else str(value)
        yield label or "Value", text


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def link_to(path, origin):
    try:
        target = Path(os.path.relpath(path, origin)).as_posix()
    except ValueError:
        target = path.as_posix()
    return quote(target, safe="/:.~-_")


def render_card(card, root, journal, filename, figure=None):
    result = [f"# {card.get('question') or card['run_id']}", "", str(brief_result(card, journal)), "",
              *[line + "  " for line in machine_and_models(card)], "",
              f"**Decision** · {card['verdict'].capitalize()}", ""]
    links = []
    for data in card.get("dataset") or []:
        if not isinstance(data,dict):
            continue
        name = data.get("path") or data.get("id")
        if isinstance(name,str):
            path = root / name.split("#",1)[0]
            if path.is_file():
                links.append(f"[{path.name}]({link_to(path, journal / 'cards')})")
    if links:
        result.extend(["**Data** · " + " · ".join(dict.fromkeys(links)), ""])
    if figure:
        result.extend([f"![Recorded run results](../figures/{figure.name})", ""])
    result += ["<details>", "<summary>Method, settings and receipts</summary>", "",
               f"Experiment `{card['experiment_id']}` · Run `{card['run_id']}`", ""]
    for title, field in [("Change", "change"), ("Observed failure", "failure"), ("Next step", "next")]:
        result.extend([f"**{title}**  ", str(card.get(field) or "Unrecorded"), ""])
    for title, field in [("Scores and intervals", "metrics"), ("Counts", "counts"), ("Models", "models"),
                         ("Machine and runtime", "environment"), ("Settings", "settings"), ("Data and licence", "dataset"), ("Cost", "cost"),
                         ("Time", "time"), ("Evidence limits", "unknowns")]:
        result.extend([f"## {title}", ""])
        values = card.get(field)
        if values:
            result.extend(["| Field | Recorded value |", "|---|---|"])
            result.extend(f"| {cell(label)} | {cell(value)} |" for label, value in value_rows(values))
        else:
            result.append("Unrecorded.")
        result.append("")
    result.extend(["## Receipts", ""])
    for receipt in card["receipts"]:
        name = receipt.get("path")
        if name:
            url = link_to(root / name, journal / "cards")
            result.append(f"- [{Path(name).name}]({url}) · SHA-256 `{receipt.get('sha256') or 'unrecorded'}`")
    result.extend(["", f"[Machine-readable card]({filename}.json)", "", "</details>", ""])
    return "\n".join(result)


def weekly_highlights(journal, cards, id_hash):
    source = journal / "highlights.json"
    if not source.is_file():
        return []
    selected = json.loads(source.read_bytes())
    section = []
    for card in sorted(cards, key=lambda item: str(item.get("observed_at") or "")):
        rid = card["run_id"]
        if rid in selected:
            text = selected[rid]
            section.append(f"- {text} [Run card](../cards/{id_hash(rid.encode())[:20]}.md)")
    if not section:
        return []
    return ["## Findings", "", *section, "", "## Run register", ""]
