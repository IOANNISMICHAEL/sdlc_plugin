---
name: audit
description: "Read-only security specialist. Audits the diff for auth, authz, injection, secrets, PII, dependency and integration risks and writes security_findings.md. Use when implementing or reviewing auth, payments, permissions, webhooks, external integrations or sensitive data flows, and in every High-Assurance plan."
argument-hint: "[optional focus, for example: the webhook handler]"
disable-model-invocation: true
context: fork
agent: security-auditor
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the audit stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
