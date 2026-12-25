from dataclasses import dataclass
from typing import Callable

@dataclass
class Finding:
    agent: str
    result: str
    sources: list[str]

def investigate(question: str, agents: dict[str, Callable], reviewer: Callable):
    findings, failures = [], {}
    for name, run in agents.items():
        try:
            finding = run(question)
            if not isinstance(finding, Finding) or finding.agent != name:
                raise ValueError("Invalid finding")
            findings.append(finding)
        except Exception as exc:
            failures[name] = type(exc).__name__
    return {"findings": findings, "failures": failures,
            "review": reviewer(question, findings, failures)}
