<p align="center">
  <img src="docs/images/aoquetenhodireito-wide-light-1k.svg#gh-light-mode-only" alt="aoquetenhodireito" width="640">
  <img src="docs/images/aoquetenhodireito-wide-dark-1k.svg#gh-dark-mode-only" alt="aoquetenhodireito" width="640">
</p>

<p align="center">
  <b>Just lost your job in Portugal. Do you qualify, how much, for how long?</b><br>
  Portuguese unemployment benefit, computed offline from the <i>consolidated</i> statute,
  with the article behind every number — and an honest upper bound instead of a confident lie.
</p>

<p align="center">
  <a href="#licença--licence"><img src="https://img.shields.io/badge/licence-MIT-blue.svg" alt="MIT"></a>
  <img src="https://img.shields.io/badge/dependencies-0-brightgreen.svg" alt="zero dependencies">
  <img src="https://img.shields.io/badge/network-none-brightgreen.svg" alt="no network">
  <img src="https://img.shields.io/badge/checks-40-brightgreen.svg" alt="40 checks">
  <img src="https://img.shields.io/badge/statute-consolidated%20DR-informational.svg" alt="statute">
</p>

<p align="center">
  <a href="README.pt.md"><b>🇵🇹 Ler em português</b></a> ·
  <a href="SKILL.md">Skill</a> ·
  <a href="AVISO-FORMAL.md">Formal notice</a> ·
  <a href="https://mowei.pt">mowei.pt</a>
</p>

---

> **Not advice, and binding on nobody.** Only Segurança Social decides.
> See [`AVISO-FORMAL.md`](AVISO-FORMAL.md).

## Three questions, today — not in three weeks

You were let go on Friday. By Monday you need to know: **do I qualify? how much?
until when?** Segurança Social will answer — after a claim and a wait. Rent does
not wait.

```bash
git clone https://github.com/yeer0s/aoquetenhodireito.git && cd aoquetenhodireito
python scripts/desemprego.py --idade 35 --dias-trabalho-24m 720 \
       --meses-com-registo 24 --remuneracao-total-12m 16800 \
       --anos-carreira-20 12 --atinge-rmmg
```

```
[TEM DIREITO - ESTIMATIVA]
constantes de 2026  ·  IAS 537.13 EUR

PRAZO DE GARANTIA (art. 22.o n.o 1): 720 de 360 dias -> CUMPRE

MONTANTE
  . Art. 28.o n.o 4: remuneracao de referencia = 16800.00 / 360 = 46.6667 EUR/dia.
  . Art. 28.o n.o 1: 65 % de 46.6667 = 30.3333 EUR/dia; x30 = 910.00 EUR/mes.
  => ate 910.00 EUR/mes

DURACAO
  . base:      420 dias  (art. 37.o n.o 1 al. b) iii))
  . acrescimo:  60 dias  (art. 37.o n.o 2 al. a), 2 quinquenios)
  => 480 dias  (~16.0 meses)

[... trimmed: the notices that follow must be read with the figure ...]
```

No install. No dependencies. CI runs Python 3.10–3.13; older versions are untested.

On Windows PowerShell, the same command on one line:

```powershell
git clone https://github.com/yeer0s/aoquetenhodireito.git; cd aoquetenhodireito
python scripts/desemprego.py --idade 35 --dias-trabalho-24m 720 --meses-com-registo 24 --remuneracao-total-12m 16800 --anos-carreira-20 12 --atinge-rmmg
```

### What each input means

| Option | What to enter |
|---|---|
| `--idade` | your age on the date you became unemployed |
| `--dias-trabalho-24m` | **days** of employed work with registered pay in the 24 months before that date (art. 22.º n.º 1 needs 360). Do **not** count days that already met the qualifying period of an earlier unemployment benefit (art. 23.º n.º 2): the tool does not remove them |
| `--meses-com-registo` | **months** with registered pay before unemployment (art. 37.º n.º 1) — a different quantity from the days above |
| `--remuneracao-total-12m` | R: total registered pay in the first 12 calendar months that precede the 2nd month before the month you became unemployed (art. 28.º n.º 4). Holiday and Christmas pay due in that period count; severance does not |
| `--anos-carreira-20` | years with registered pay within the last 20 years (art. 37.º n.º 2). Optional, but without it the duration can be longer than shown |
| `--atinge-rmmg` | add it if the monthly pay behind R was at least the minimum wage (art. 29.º n.º 5) |
| `--beneficio-anterior sim/nao` | whether you received unemployment benefit before (art. 37.º n.º 3); `sim` needs `--meses-apos-anterior` and `--anos-apos-anterior` |
| `--facto CHAVE` | declares a refusal fact; `--recusas` lists the keys |
| `--data-desemprego AAAA-MM-DD` | the day **after** the contract ends: a contract ending 2026-12-30 means unemployment on 2026-12-31 (art. 21.º n.º 1); for former invalidity pensioners the date is a different one (n.º 2). Optional; warns when this program's IAS and minimum wage are from another year, and from 2026-12-31 on says the social benefit was revoked. If you leave it out in a run on or after that day, any answer that depends on the social benefit asks for it |
| `--caso FILE.json` | the whole case as JSON instead of options (it cannot be mixed with them) |

Your real figures are in Segurança Social Direta. `python scripts/desemprego.py --help`
has the full list. Impossible input (negative pay, zero pay when there is an amount to compute, a
negative count, a misspelled key) is an error, never a number.

### Using it as a skill

`SKILL.md` at the repository root is the skill file. For Claude Code, copy or
clone this folder to `~/.claude/skills/aoquetenhodireito/` (it must keep
`SKILL.md`, `scripts/` and `assets/` together); the assistant then runs
`scripts/desemprego.py` locally. Nothing is installed and nothing leaves the
machine.

## The number this tool cannot compute — said first, not in a footnote

Art. 29.º n.º 2 caps the benefit at **75 %** of the **net** reference
remuneration — a cap that yields only to the 1 × IAS minimum (n.º 1, final part) —
and n.º 3 says the benefit can **in no case** exceed that net remuneration. Art.
29.º n.º 4 defines net as gross minus the contributory rate **and income-tax
withholding**.

Your withholding depends on bracket, marital status, dependants and region. An
offline program that never asks your tax situation **cannot** apply those caps
without inventing a number. It only applies n.º 3 on **gross** pay (R/12), which is
never below net.

So the figure is an **upper bound** on what arts. 28.º and 29.º give for the facts
you declared. The real amount can be **lower**. It can be **higher** in two
cases, and the output says both:

- **Art. 28.º-A — a 10 % uplift.** Where, in the same household, both spouses or
  partners, or the single parent, have dependent children (or equivalent) and
  receive unemployment benefit or a cessation-of-activity benefit (n.º 1); or where
  a couple has dependent children (or equivalent) and the other partner is
  unemployed without benefit and registered with the public employment service
  (n.os 2 and 3). **You must apply for it, with proof.** The engine does **not**
  compute it: the statute does not say how it combines with the art. 29.º limits.
- **Art. 29.º n.º 5 left unanswered.** Without `--atinge-rmmg` the 1.15 × IAS
  floor is not applied. Where that floor could raise the figure, the output says
  to what (for example €598.00 → €617.70).

A check fails if any qualifying output omits this.

A tool that gave you a confident €910 when the truth was €700 would do more damage
than one that leaked your data, because you would have signed a lease on it.

## Direction of error — the inverse of the sibling project

In [`porreceber`](https://github.com/yeer0s/porreceber) the dangerous error is
declaring a live debt dead. **Here it is overstating a benefit.**

So for the **duration**, where the text of the statute leaves a reading open, this
engine takes the one that gives fewer days and says so in the output. The
**amount** is an upper bound, with the two exceptions above. And a check tests
**behaviour**: more salary can never yield less benefit, more career can never
yield fewer days.

## Not a dead end

Failing the 360-day qualifying period (art. 22.º n.º 1) does **not** end it. Art.
22.º n.º 2 opens the **social** unemployment benefit at 180 days in 12 months, and
n.º 3 drops it to **120 days** where the job ended by expiry of a fixed-term
contract. Anyone who stops reading at "you don't qualify" loses a benefit they may
be entitled to — and a check fails if that output doesn't say so.

**This route closes on 31 December 2026.** Decreto-Lei n.º 166/2026, de 13 de
agosto, revokes art. 22.º n.os 2–4 and art. 24.º with effect from that date, and
the social unemployment benefit ends. People already receiving it on that date
keep it to the end of their period (art. 61.º n.º 2 do Decreto-Lei n.º 166/2026);
a claim still pending then is not clearly covered — ask Segurança Social. The
successor is the *majoração por desemprego* (art. 27.º do Decreto-Lei n.º
166/2026) inside the new *prestação social única* (PSU),
a means-tested household benefit (art. 8.º n.º 1 of the same decree-law):
the uplift tops the household's PSU up to 80 % of the IAS, only during the
first six months of the PSU, and — where no unemployment benefit was granted
before — only with 120 days of employed work in the 12 months before the
unemployment. The PSU itself also depends on the general conditions of art. 8.º of the
same decree-law, income and asset limits among them. The qualifying periods, amounts and durations of the
contribution-based benefit this tool computes are not changed. The output already
warns about this, and a check fails if it stops. **Declare the date**
(`--data-desemprego`): from 2026-12-31 on, the output says the social benefit was
revoked and points to the PSU uplift and its conditions instead. **Without a date**, a
run on or after that day does not guess: where the answer depends on the social
benefit, the output asks for the date and says why. Everything else is unchanged. The
tool does not compute the PSU or check its conditions.

## What it refuses to compute

| Fact | Why | Article |
|---|---|---|
| self-employed | the statute covers employees (*por conta de outrem*) | 8.º n.º 1 |
| not resident in Portugal | entitlement requires national residence | 8.º n.º 1 |
| former invalidity pensioner | own amounts and start date | 8.º n.º 3 |
| partial benefit | autonomous calculation regime | 33.º |
| voluntary exit without cause | no involuntary unemployment, no right — **but resignation *with* just cause IS involuntary, and so is resignation by a worker with domestic-violence victim status (art. 9.º n.º 7)** | 9.º n.º 6 |
| attributable dismissal, no court action | the presumption needs proof of proceedings | 9.º n.º 2 |
| **social** benefit (means test) | the DL 70/2010 equivalence scale isn't captured | 24.º n.º 2 |

Declare a fact with `--facto KEY` (`--recusas` lists the keys) or under `factos`
in a `--caso` JSON file.

**Foreign nationals:** residence in Portugal is not enough. Art. 8.º n.º 2 also
requires a valid residence title, the receipt for its renewal request, or one of the
other titles it lists. The engine assumes you have one; it does not ask.

A tool that answers everything is lying about something.

## How you know it's right

Not because the suite is green. Because it **knows how to go red**:

```bash
python scripts/oracle.py --crosscheck      # 108960 combinations, two independent paths
python scripts/oracle.py --mutation-test   # restores the dead 2012/13 uplift, demands red
python scripts/oracle.py --blind-spots     # what this engine does NOT cover
python scripts/sweep.py --self-test        # proves the gate can fail and recover
python scripts/mutants.py                  # mutants against the product invariants
python scripts/sweep.py                    # 40 checks
python scripts/offline_audit.py            # static proof: no import/call path to the network
```

- **Two independent implementations.** The engine computes `(R/360) × 0.65 × 30`;
  the oracle computes `(R/12) × 0.65` and **never divides by 360**. Duration is
  resolved by ordered-boundary search rather than table scan.
  *Honest limit:* they are algebraically equivalent, so they catch transcription
  and rounding errors, **not** misreadings of the law. For those, the verbatim
  capture and adversarial review are the control.
- **A check that turns red by itself on 1 January.** IAS and RMMG change every
  year; the gate fails once the constants year falls behind the system year.
  Nobody has to remember.
- **The dead uplift is registered as dead.** The 10 % uplifts from Leis 66-B/2012
  and 83-C/2013 appear as *Notas* to art. 28.º in the DR's consolidated view and
  are easy to mistake for live law. Restoring them would inflate every figure by
  10 % — that is exactly the `--mutation-test` mutant.
- **Product invariants**, not just arithmetic: always label the figure an upper
  bound, with the conditions that depends on (art. 28.º-A, minimum wage not
  confirmed); always say the duration can be **shorter** — and, where a previous
  benefit is declared, that it can be **longer** under art. 37.º n.º 5, which is
  not modelled; when the career years are omitted, say it can be **longer** instead
  of calling it an upper bound; never promise an amount; always state that entitlement assumes
  involuntary unemployment under art. 9.º; always explain the art. 28.º n.º 4 window for R; always route a failed qualifying period
  to the social benefit or, from 2026-12-31, to the PSU uplift, asking for the date when
  it is missing; always warn that art. 36.º n.º 1 counts from the **claim
  date**, not the job-loss date; declaring a previous benefit **never lengthens**
  the duration, and shortens it where art. 37.º n.º 3 says so. Each has a mutant
  proving the check bites.

## Fully offline — structurally, not as a promise

Zero dependencies, zero network calls, zero telemetry. Someone using this is
typing their salary history while unemployed — a financial-vulnerability profile.
None of it leaves the machine. `offline_audit.py` proves there is no import- or
call-level path to the network, and CI re-runs the **entire gate with the socket
layer disabled** — the dynamic proof, not just the static one. Stated precisely:
the AST audit is not a sandbox and would not stop a determined malicious
contributor; the CI socket job and the fact that every PR is read are the real
controls. See [`SECURITY.md`](SECURITY.md).

## Sources

- **DL n.º 220/2006, CONSOLIDATED version** — arts. 8.º, 9.º, 21.º, 22.º, 23.º, 24.º, 28.º,
  29.º, 30.º, 35.º, 36.º, 37.º, 38.º, captured verbatim in
  [`assets/law/`](assets/law/). Source: **Diário da República**, the official
  journal — not a private compilation.
- **DL n.º 166/2026, 13 August** — excerpts of arts. 8.º, 27.º, 49.º, 61.º, 62.º and 63.º,
  same folder: the end of the social benefit and the PSU uplift.
- **IAS 2026: €537.13** — Portaria n.º 480-A/2025/1, 30 December.
- **RMMG 2026: €920.00** — Decreto-Lei n.º 139/2025, 29 December.
- **Art. 28.º-A** (added by DL n.º 119/2021) is **cited, not captured**.

The consolidated version is not a detail: this statute has been amended more than
a dozen times, and the qualifying periods, amounts and durations were all touched.

## Related

- **[porreceber](https://github.com/yeer0s/porreceber)** — is that old debt still collectable?
- **[AoCentimo](https://github.com/yeer0s/AoCentimo)** — Portuguese IRS engine
- **[recibosegarantia](https://github.com/yeer0s/recibosegarantia)** — receipts, e-Fatura QR, EU guarantees

## Licença · Licence

MIT — see [`LICENSE`](LICENSE). Unmodified, no additional restrictions.

## Support

Free and MIT, forever. If it helped on a bad week:

☕ [Buy me a coffee](https://buymeacoffee.com/letsmoweis) · [Ko-fi](https://ko-fi.com/letsmowei)

Built alongside **[mowei.pt](https://mowei.pt)** — Portuguese consumer comparison
for energy, telecoms, insurance, banking and more.
