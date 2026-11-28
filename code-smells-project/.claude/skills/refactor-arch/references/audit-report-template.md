# Audit report template (Phase 2)

Render the report exactly in this shape. Labels, delimiters and field names are literal and never translated. The text after `Description:`, `Impact:` and `Recommendation:` is written in the user's conversation language (default pt-BR).

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <name>
Stack:   <Language + Framework>
Files:   <N> analyzed | ~<LOC> lines of code

## Summary
CRITICAL: n | HIGH: n | MEDIUM: n | LOW: n
Deprecated APIs: <n found | none found>

## Findings

### [CRITICAL] <Anti-pattern name> (AP-xx)
File: <path>:<line or start-end>[, <path>:<lines>…]
Description: <what exactly is wrong, quoting the identifier/value>
Impact: <consequence>
Recommendation: <concrete fix, referencing playbook T-xx>

… (sorted CRITICAL → HIGH → MEDIUM → LOW)

================================
Total: <n> findings
================================
```

## Rules

- One finding per distinct problem. Group identical occurrences of the same anti-pattern in the same file into one finding that lists all lines (`File: models/user.py:12, 40-44, 91`). The same anti-pattern in different files may be one finding with several `path:lines` entries when the fix is identical, otherwise separate findings.
- Every finding cites exact lines that you verified by reading them. Never cite a range you did not read.
- Paths are relative to the project root. Line numbers are those of the code as it is at audit time (before any refactoring).
- Sort strictly CRITICAL, HIGH, MEDIUM, LOW. Inside a severity, order by impact.
- The title is the catalog name and the `(AP-xx)` id. The severity tag is the catalog severity unless the entry allows a downgrade (AP-20); explain the downgrade in the Description.
- Summary counts must equal the findings listed; `Total` equals the sum. `Deprecated APIs:` counts the findings of AP-17 (number of distinct occurrences, e.g. `3 found`) or says `none found`.
- Quote the real identifier or value in the Description (variable name, function, literal shape). For secrets, quote the variable name and describe the value rather than reproducing a real credential in full.
- The Recommendation names the playbook transformation (`T-xx`) and the concrete action for this code.
- Do not pad: only real findings. If fewer than 5, re-scan file by file before concluding.
- Print nothing between the report's closing delimiter and the confirmation question except the question itself.

## Filled example (generic domain)

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: shop-api
Stack:   Python + Flask 2.2
Files:   6 analyzed | ~740 lines of code

## Summary
CRITICAL: 2 | HIGH: 1 | MEDIUM: 1 | LOW: 1
Deprecated APIs: 1 found

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: app.py:8
Description: SECRET_KEY é definida como literal no código ('change-me-123') e usada para assinar sessões.
Impact: Qualquer pessoa com acesso ao repositório consegue forjar sessões.
Recommendation: Mover para um módulo de configuração lido de variáveis de ambiente (T-01).

### [CRITICAL] SQL Injection (AP-02)
File: models/product.py:31, models/product.py:58-60
Description: A query em search_products concatena o parâmetro `term` com f-string dentro de cursor.execute.
Impact: Leitura/alteração arbitrária do banco via parâmetro de busca.
Recommendation: Usar placeholders parametrizados (T-02).

### [HIGH] Business Logic in Controllers (AP-07)
File: routes/orders.py:22-71
Description: O handler create_order calcula desconto, valida estoque e grava itens diretamente.
Impact: Regras não reutilizáveis nem testáveis sem HTTP.
Recommendation: Extrair para controller/model e deixar a rota apenas mapear request/response (T-03, T-15).

### [MEDIUM] Deprecated APIs (AP-17)
File: models/order.py:14
Description: datetime.utcnow() está deprecated desde o Python 3.12.
Impact: Quebra em upgrades e gera datetimes sem timezone.
Recommendation: Usar datetime.now(timezone.utc) (T-12).

### [LOW] Magic Numbers (AP-22)
File: controllers/order_controller.py:19
Description: O literal 0.1 aplica desconto sem nome nem documentação.
Impact: Regra escondida; mudanças exigem caça ao número.
Recommendation: Extrair constante nomeada (T-14).

================================
Total: 5 findings
================================
```
