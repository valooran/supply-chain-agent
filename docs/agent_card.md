# Agent card: Supply Chain Agent

| Field   | Value                                                                     |
| ------- | ------------------------------------------------------------------------- |
| Version | Latest commit on main (each deployed image is tagged with its commit SHA) |
| Model   | Claude, set by the MODEL_NAME setting                                     |
| Status  | Portfolio project, sample data only                                       |

## Purpose

Helps buyers find late POs, check stock, look up purchasing policy and draft supplier follow-ups.

## Not for

Sending emails, changing or cancelling POs, approving spend, or legal and contract decisions.

## Users and roles

| Role     | Can                                                | Cannot                        |
| -------- | -------------------------------------------------- | ----------------------------- |
| Viewer   | Ask about POs, stock and policy                    | Request email drafts          |
| Approver | Everything a viewer can, plus request email drafts | Send email or change any data |

## Tools and access

| Tool                                          | Data                                  | Access                            |
| --------------------------------------------- | ------------------------------------- | --------------------------------- |
| read_purchase_orders                          | PO spreadsheet                        | Read                              |
| get_stock, search_items, list_low_stock (MCP) | Inventory database                    | Read only, enforced at two levels |
| search_policies                               | Policy documents                      | Read                              |
| draft_supplier_email                          | PO facts and the communication policy | Creates a draft only              |

## Guardrails

- At most 8 steps per question, and at most 2 email revision rounds
- Suspicious text in tool results is redacted, and tool output is treated as data, not instructions
- Answers only from tool results, and says when data or policy doesn't cover a question
- Any action that would affect the outside world requires a human

## Known limits and risks

- Pattern-based injection detection can miss reworded attacks; the other defense layers remain
- Retrieval can rank a related policy section above the best one; returning the top 3 reduces this
- Uses sample data only and is not connected to real systems

## Monitoring and quality

- Langfuse traces every model and tool call, with tokens and timings
- 15-case eval suite; results in docs/eval_results.md
- Container logs in Azure Log Stream; redaction events are logged as warnings
