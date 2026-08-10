"""
alert.py
~~~~~~~~

Pluggable notification backends for anomaly alerts.

Two backends are included:
    - ConsoleAlerter: prints to stdout (default, always works)
    - EmailAlerter:   sends an email via SMTP (opt-in, needs real
                      credentials supplied by the caller/environment)

Keeping this behind a small common interface (`.send(subject, body)`)
makes it trivial to add a Slack/webhook backend later without
touching the rest of the codebase.
"""

from __future__ import annotations

import smtplib
from abc import ABC, abstractmethod
from email.mime.text import MIMEText
from typing import List

from .anomaly import AnomalyResult


class Alerter(ABC):
    @abstractmethod
    def send(self, subject: str, body: str) -> None:
        ...


class ConsoleAlerter(Alerter):
    """Default alerter — just prints. Zero configuration required."""

    def send(self, subject: str, body: str) -> None:
        print(f"\n[ALERT] {subject}\n{'-' * (len(subject) + 7)}\n{body}\n")


class EmailAlerter(Alerter):
    """
    Sends alerts via SMTP. Credentials are passed in explicitly (never
    hard-code secrets in source) — e.g. read them from environment
    variables in the calling code.
    """

    def __init__(self, smtp_host: str, smtp_port: int, username: str, password: str, to_addr: str):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.to_addr = to_addr

    def send(self, subject: str, body: str) -> None:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = self.username
        msg["To"] = self.to_addr

        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            server.starttls()
            server.login(self.username, self.password)
            server.sendmail(self.username, [self.to_addr], msg.as_string())


def format_anomaly_alert(ticker: str, anomalies: List[AnomalyResult]) -> str:
    """Build a human-readable alert body from a list of flagged anomalies."""
    lines = [f"{len(anomalies)} anomaly(ies) detected for {ticker}:\n"]
    for a in anomalies:
        direction = "spike" if a.daily_return > 0 else "drop"
        lines.append(
            f"  - {a.date}: close={a.close:.2f}  return={a.daily_return:+.2%}  "
            f"z-score={a.z_score:+.2f}  ({direction})"
        )
    return "\n".join(lines)
