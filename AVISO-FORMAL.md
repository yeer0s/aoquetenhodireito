# Aviso Formal · Formal Notice

> **Estatuto deste documento.** Isto é um **aviso**, não uma condição de licença.
> O software é distribuído sob a licença MIT, sem modificações e sem restrições
> adicionais — ver `LICENSE`. Nada neste ficheiro limita os direitos que a MIT
> concede. Se alguma frase aqui parecer contradizer a MIT, **prevalece a MIT**.
>
> *Status of this document. This is a **notice**, not a licence condition. The
> software is MIT, unmodified, with no additional restrictions. Where this file
> appears to conflict with MIT, **MIT prevails**.*

---

## Português

### 1. Isto não é aconselhamento, e não vincula ninguém

`aoquetenhodireito` é uma **ferramenta de apoio à decisão**. Não é aconselhamento
jurídico, financeiro nem fiscal.

Sobretudo: **não vincula a Segurança Social**. A decisão sobre o seu direito, o
montante e a duração é do Instituto da Segurança Social, e só dele. Um resultado
deste programa não é um deferimento, não é uma promessa, e não pode ser invocado
perante nenhuma entidade.

Nem os autores nem o projecto Mowei têm qualquer relação com a Segurança Social.

### 2. O valor apresentado é um LIMITE SUPERIOR

Esta é a limitação mais importante do programa, e não está escondida numa nota.

O art. 29.º n.º 2 do DL 220/2006 limita o subsídio a **75 %** do valor **líquido**
da remuneração de referência — limite que só cede perante o mínimo de 1 × IAS
(parte final do n.º 1) — e o n.º 3 proíbe, **em qualquer caso**, que o subsídio
exceda esse valor líquido. O n.º 4 define líquido como o ilíquido menos a taxa
contributiva **e a taxa de retenção do IRS**.

A sua retenção de IRS depende do escalão, do estado civil, do número de
dependentes e da região. Este programa **não pergunta** a sua situação fiscal e
por isso **não pode** aplicar esses tectos: só aplica o n.º 3 sobre o valor
**ilíquido**, que nunca é inferior ao líquido.

**Consequência prática:** o valor que a Segurança Social apurar pode ser **menor**
do que o apresentado aqui. **Não assuma compromissos financeiros — rendas,
prestações, créditos — com base neste número.**

**As duas situações em que pode ser maior**, ambas ditas na saída do programa:

- a **majoração de 10 % do art. 28.º-A** (agregados com filhos ou equiparados a
  cargo em que ambos os cônjuges ou pessoas em união de facto, ou o parente único,
  são titulares de subsídio de desemprego ou de um subsídio por cessação de
  atividade; ou em que o outro membro do casal está desempregado sem subsídio e
  inscrito no serviço público de emprego). Depende de **requerimento**, e o
  programa **não a calcula**: a lei não diz como se combina com os limites do art.
  29.º;
- o **piso de 1,15 × IAS do art. 29.º n.º 5**, quando não indicou se as
  remunerações atingem a RMMG (`--atinge-rmmg`).

### 3. A responsabilidade é de quem decide

O motor calcula a partir dos números **que o utilizador introduz**: dias de
trabalho, meses com registo de remunerações, total de remunerações, anos de
carreira. Não os verifica e não os pode verificar.

Um erro de um dia no prazo de garantia, ou de um mês no registo de remunerações,
muda o resultado e passa em todos os testes deste repositório. Os seus números
reais estão na Segurança Social Direta — confirme-os lá.

Isto decorre da arquitectura: o programa corre **inteiramente na sua máquina**,
sem rede e sem telemetria. Nada é transmitido, ninguém do outro lado vê o seu
caso — e por isso ninguém do outro lado o pode validar. A privacidade e a
responsabilidade são o mesmo facto visto de dois lados.

### 4. Limites conhecidos, declarados

- O **art. 37.º n.os 3 e 4** só é aplicado se **declarar** que já recebeu
  prestações de desemprego, e com os meses e anos de registo que indicar. Se não o
  declarar, a duração é o cálculo bruto e pode ser **menor**. O **n.º 5** não está
  modelado (só pode alongar). O **art. 36.º n.º 5** (dias deduzidos por
  requerimento fora de prazo) também não — pode encurtar.
- O **subsídio social de desemprego** é porta de recusa: a escala de equivalência
  da condição de recursos (DL n.º 70/2010) não está capturada. O DL n.º 166/2026
  revogou-o com efeitos a 31 de dezembro de 2026; a prestação social única (PSU) que a
  saída indica para desemprego a partir dessa data também não é calculada: o montante e a
  duração dela (arts. 25.º e 30.º desse decreto-lei) não estão capturados. Se **não
  declarar a data** do desemprego, um caso corrido a partir desse dia cuja resposta dependa
  do subsídio social pede-a; o programa não a adivinha.
- **Transição de 31 de dezembro de 2026 — o programa não decide** três situações: desemprego
  anterior com pedido feito, ou ainda pendente, depois dessa data (o art. 61.º n.º 2 do DL
  n.º 166/2026 só fala em titulares); subsídio de desemprego que se esgota depois dessa
  data, por desemprego anterior; e quem recebe o subsídio social nessa data, volta a
  trabalhar e perde esse emprego.
- **Art. 27.º do DL n.º 166/2026:** o n.º 5 remete para dias referidos nos «n.os 2 e 3», mas
  o n.º 2 não refere dias; a saída não menciona o n.º 5.
- **As condições gerais da PSU estão no art. 8.º do DL n.º 166/2026** e incluem limites de
  rendimentos e de património; as do art. 27.º são só as da majoração. A saída resume-as para
  desemprego a partir de 31 de dezembro de 2026 e quando pede a data, mas o programa **não as
  verifica**. O texto para desemprego anterior diz apenas que a PSU tem condição de recursos,
  e cita o art. 27.º em vez do art. 8.º.
- **Prestação de desemprego anterior:** os dias que já preencheram o prazo de garantia dela
  não contam para um novo prazo de garantia (art. 23.º n.º 2 do DL n.º 220/2006). O programa
  **não retira** esses dias: não os inclua nos que declarar.
- A nova redacção do **art. 28.º-A n.º 5** do DL n.º 220/2006 (dada pelo art. 49.º do DL n.º
  166/2026) não está refletida no programa.
- O texto legal em `assets/law/` vem do **Diário da República** (versão
  consolidada), mas uma captura tem **data**. A lei muda.
- O **IAS** e a **RMMG** mudam todos os anos. O gate falha quando ficam para trás
  do ano corrente, mas isso deteta a viragem do ano — não uma alteração a meio.
- Nenhum caso de teste vem de uma **decisão real** da Segurança Social.

### 5. Onde obter a resposta que vincula

- **Segurança Social Direta** — [seg-social.pt](https://www.seg-social.pt)
- **Linha Segurança Social** — 300 502 502 (dias úteis)
- **IEFP / centro de emprego** — a inscrição é condição do subsídio
- **Apoio judiciário**, se precisar de contestar uma decisão —
  [seg-social.pt/protecao-juridica](https://www.seg-social.pt/protecao-juridica)

### 6. Sem garantia

Nos termos da licença MIT, o software é fornecido **"tal como está"**, sem
garantia de qualquer espécie. Os autores não respondem por quaisquer danos,
incluindo decisões financeiras tomadas com base nas suas estimativas.

---

## English

### 1. Not advice, and binding on no one

`aoquetenhodireito` is a **decision-support tool** — not legal, financial or tax
advice. Above all it **does not bind Portuguese Social Security**, which is the
only body that decides entitlement, amount and duration. A result here is not an
approval and cannot be relied on before any authority.

### 2. The figure shown is an UPPER BOUND

Art. 29.º n.º 2 of DL 220/2006 caps the benefit at **75 %** of the **net**
reference remuneration — a cap that yields only to the 1 × IAS minimum — n.º 3
says it can **in no case** exceed that net remuneration, and n.º 4 defines net as
gross minus the contributory rate **and income-tax withholding**. Withholding
depends on bracket, marital status, dependants and region — this program does not
ask, and therefore **cannot** apply those caps; it only applies n.º 3 on **gross**
pay, which is never below net.

The amount Social Security determines may be **lower** than shown here. **Do not
commit to rent, loans or instalments on the basis of this figure.**

It can be **higher** in two situations, both stated in the output: the **10 %
uplift of art. 28.º-A** (households with dependent children, or equivalent, where
both partners, or the single parent, receive unemployment benefit or a
cessation-of-activity benefit, or where the other partner is unemployed without
benefit and registered with the public employment service — on application; **not
computed**, because the statute does not say how it combines with the art. 29.º
limits), and the **1.15 × IAS floor of art. 29.º n.º 5** when you did not say
whether your pay reached the minimum wage (`--atinge-rmmg`).

### 3. Responsibility sits with the person deciding

The engine computes from figures **the user supplies** and cannot verify them. A
one-day error in the qualifying period changes the result and passes every test
in this repository. Your real figures are in Segurança Social Direta.

This follows from the architecture: it runs **entirely on your machine**, with no
network and no telemetry. Nothing is transmitted — so nobody on the other side
can validate it either.

### 4. Declared limits

Art. 37.º n.os 3–4 (prior unemployment spells, returning to work in the first six
months) is applied **only if you declare** the prior benefit and the months and
years you enter; undeclared, the duration may be **shorter** than calculated.
N.º 5 is **not modelled** (it can only lengthen); nor is art. 36.º n.º 5 (days
deducted for a late claim), which can shorten. The social unemployment benefit is a refusal gate; DL 166/2026 revoked
it with effect from 31 December 2026, and the PSU the output points to from that date is not
computed either: its amount and duration (arts. 25.º and 30.º of that decree-law) are not
captured. If you **do not declare the date** of unemployment, a case run on or after that day
whose answer depends on the social benefit asks for it; the program does not guess. IAS and
RMMG change annually. No test case comes from a real Social Security decision.

The program does **not decide**: earlier unemployment with a claim made, or still pending,
after 31 December 2026 (art. 61.º n.º 2 of DL 166/2026 speaks only of *titulares*, current
holders); an unemployment benefit that runs out after that date, for earlier unemployment; or
someone receiving the social benefit on that date who works again and then loses the job. Art.
27.º n.º 5 of DL 166/2026 refers to day counts in "n.os 2 e 3", but n.º 2 has none; the output
does not mention n.º 5. The new wording of art. 28.º-A n.º 5 of DL 220/2006 is not reflected.

The PSU's general conditions are in art. 8.º of DL 166/2026 and include income and asset limits;
those in art. 27.º are only the uplift's. The output summarises them for unemployment from 31
December 2026 and when it asks for the date, but the program does **not check them**. The text
for earlier unemployment only says the PSU is means-tested, and cites art. 27.º instead of art.
8.º.

Days that already met the qualifying period of an earlier unemployment benefit do not count
towards a new one (art. 23.º n.º 2 of DL 220/2006). The program does **not remove** those days:
leave them out of the days you declare.

### 5. No warranty

Provided **"as is"** under MIT, without warranty of any kind. The authors accept
no liability for any damages, including financial decisions based on its estimates.

---

*Última revisão: 2026-12-29 · [mowei.pt](https://mowei.pt)*
