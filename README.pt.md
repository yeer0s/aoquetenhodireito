<p align="center">
  <img src="docs/images/aoquetenhodireito-wide-light-1k.svg#gh-light-mode-only" alt="aoquetenhodireito" width="640">
  <img src="docs/images/aoquetenhodireito-wide-dark-1k.svg#gh-dark-mode-only" alt="aoquetenhodireito" width="640">
</p>

<p align="center">
  <b>Ficou sem emprego. Tem direito? Quanto? Até quando?</b><br>
  Subsídio de desemprego calculado <i>offline</i> a partir da versão <b>consolidada</b>
  do DL 220/2006, com o artigo por trás de cada número — e um limite superior honesto
  em vez de uma mentira confiante.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-blue.svg" alt="MIT">
  <img src="https://img.shields.io/badge/depend%C3%AAncias-0-brightgreen.svg" alt="zero dependências">
  <img src="https://img.shields.io/badge/rede-nenhuma-brightgreen.svg" alt="sem rede">
  <img src="https://img.shields.io/badge/verifica%C3%A7%C3%B5es-40-brightgreen.svg" alt="40 verificações">
</p>

<p align="center">
  <a href="README.md"><b>🇬🇧 Read in English</b></a> ·
  <a href="SKILL.md">Skill</a> ·
  <a href="AVISO-FORMAL.md">Aviso formal</a> ·
  <a href="https://mowei.pt">mowei.pt</a>
</p>

---

> **Não é aconselhamento, e não vincula ninguém.** Quem decide é a Segurança Social.
> Ver [`AVISO-FORMAL.md`](AVISO-FORMAL.md).

## Três perguntas, hoje — não daqui a três semanas

Foi dispensado na sexta. Na segunda precisa de saber: **tenho direito? quanto? até
quando?** A Segurança Social responde — depois de um requerimento e de uma espera.
A renda não espera.

```bash
git clone https://github.com/yeer0s/aoquetenhodireito.git && cd aoquetenhodireito
python scripts/desemprego.py --idade 35 --dias-trabalho-24m 720 \
       --meses-com-registo 24 --remuneracao-total-12m 16800 \
       --anos-carreira-20 12 --atinge-rmmg
```

```bash
python scripts/desemprego.py --tabela    # a tabela do art. 37.º, tal como está na lei
python scripts/desemprego.py --recusas   # o que recusa calcular, e ao abrigo de quê
```

Sem instalação. Sem dependências. O CI corre Python 3.10–3.13; versões mais
antigas não são testadas.

No Windows PowerShell, o mesmo comando numa só linha:

```powershell
git clone https://github.com/yeer0s/aoquetenhodireito.git; cd aoquetenhodireito
python scripts/desemprego.py --idade 35 --dias-trabalho-24m 720 --meses-com-registo 24 --remuneracao-total-12m 16800 --anos-carreira-20 12 --atinge-rmmg
```

### O que é cada valor

| Opção | O que indicar |
|---|---|
| `--idade` | a sua idade à data do desemprego |
| `--dias-trabalho-24m` | **dias** de trabalho por conta de outrem com registo de remunerações nos 24 meses anteriores (o art. 22.º n.º 1 exige 360). **Não** conte os dias que já preencheram o prazo de garantia de uma prestação anterior (art. 23.º n.º 2): a ferramenta não os retira |
| `--meses-com-registo` | **meses** com registo de remunerações antes do desemprego (art. 37.º n.º 1) — uma grandeza diferente dos dias acima |
| `--remuneracao-total-12m` | R: total das remunerações registadas nos primeiros 12 meses civis que precedem o 2.º mês anterior ao do desemprego (art. 28.º n.º 4). Contam os subsídios de férias e de Natal devidos nesse período; compensações por cessação não |
| `--anos-carreira-20` | anos com registo de remunerações nos últimos 20 anos (art. 37.º n.º 2). Opcional, mas sem ela a duração pode ser maior do que a mostrada |
| `--atinge-rmmg` | junte-a se as remunerações mensais por trás de R atingiam o salário mínimo (art. 29.º n.º 5) |
| `--beneficio-anterior sim/nao` | se já recebeu prestações de desemprego (art. 37.º n.º 3); `sim` exige `--meses-apos-anterior` e `--anos-apos-anterior` |
| `--facto CHAVE` | declara um facto de recusa; `--recusas` lista as chaves |
| `--data-desemprego AAAA-MM-DD` | o dia **seguinte** ao da cessação do contrato: um contrato que termina a 2026-12-30 dá desemprego a 2026-12-31 (art. 21.º n.º 1); para ex-pensionistas de invalidez a data é outra (n.º 2). Opcional; avisa quando o IAS e a RMMG do programa são de outro ano e, a partir de 2026-12-31, diz que o subsídio social foi revogado. Se a omitir numa corrida desse dia em diante, uma resposta que dependa do subsídio social pede-a |
| `--caso FICHEIRO.json` | o caso inteiro em JSON, em vez das opções (não se pode misturar com elas) |

Os seus números reais estão na Segurança Social Direta. A lista completa está em
`python scripts/desemprego.py --help`. Uma entrada impossível (remuneração
negativa, ou zero quando há montante a calcular, uma contagem negativa, uma chave
mal escrita) dá erro, nunca um número.

### Usar como skill

O `SKILL.md` na raiz do repositório é o ficheiro da skill. No Claude Code, copie
ou clone esta pasta para `~/.claude/skills/aoquetenhodireito/` (o `SKILL.md`, o
`scripts/` e o `assets/` têm de ficar juntos); o assistente corre o
`scripts/desemprego.py` localmente. Nada é instalado e nada sai da máquina.

## O número que esta ferramenta NÃO consegue calcular — dito à cabeça

O art. 29.º n.º 2 limita o subsídio a **75 %** do valor **líquido** da remuneração
de referência — limite que só cede perante o mínimo de 1 × IAS (parte final do
n.º 1) — e o n.º 3 proíbe, **em qualquer caso**, que o subsídio exceda esse valor
líquido. O n.º 4 define líquido como o ilíquido menos a taxa contributiva **e a
retenção de IRS**.

A sua retenção depende do escalão, do estado civil, dos dependentes e da região.
Um programa offline que não pergunta a situação fiscal **não pode** aplicar esses
tectos sem inventar um número. Aplica só o n.º 3 sobre o **ilíquido** (R/12), que
nunca é inferior ao líquido.

Por isso o valor é um **limite superior** do que os arts. 28.º e 29.º dão com os
factos declarados. O real pode ser **menor**. Pode ser **maior** em dois casos, e
a saída diz ambos:

- **Art. 28.º-A — majoração de 10 %.** Quando, no mesmo agregado familiar, ambos
  os cônjuges ou pessoas em união de facto, ou o parente único no agregado
  monoparental, têm filhos ou equiparados a cargo e são titulares de subsídio de
  desemprego ou de um subsídio por cessação de atividade (n.º 1); ou quando o
  casal tem filhos ou equiparados a cargo e o outro está desempregado sem subsídio
  e inscrito no serviço público de emprego (n.os 2 e 3). **Tem de ser requerida,
  com prova.** O motor **não a calcula**: a lei não diz como se combina com os
  limites do art. 29.º.
- **Art. 29.º n.º 5 sem resposta.** Sem `--atinge-rmmg` o piso de 1,15 × IAS não é
  aplicado. Quando esse piso pode elevar o valor, a saída diz para quanto
  (por exemplo 598,00 € → 617,70 €).

Há uma verificação que falha se alguma saída com direito o omitir.

Uma ferramenta que lhe desse 910 € com ar de certeza quando a verdade eram 700 €
faria mais estragos do que uma que lhe entornasse os dados, porque já tinha
assinado o contrato de arrendamento.

## Direcção do erro — a inversa do projecto irmão

No [`porreceber`](https://github.com/yeer0s/porreceber) o erro perigoso é declarar
morta uma dívida viva. **Aqui é sobrestimar um apoio.**

Na **duração**, onde o texto da lei deixa uma leitura em aberto, este motor escolhe
a que dá menos dias e di-lo na saída. O **montante** é um limite superior, com as
duas excepções acima. E há uma verificação que testa **comportamento** — mais
salário nunca pode dar menos subsídio, mais carreira nunca pode dar menos dias.

## Não é um beco sem saída

Falhar o prazo de garantia de 360 dias (art. 22.º n.º 1) **não** encerra o
assunto. O n.º 2 abre o **subsídio social** com 180 dias em 12 meses, e o n.º 3
baixa-o para **120 dias** quando o desemprego vem da caducidade de um contrato a
termo. Quem parar de ler no «não tem direito» perde uma prestação a que pode ter
direito — e há uma verificação que falha se essa saída não o disser.

**Este caminho fecha a 31 de dezembro de 2026.** O Decreto-Lei n.º 166/2026, de
13 de agosto, revoga os n.os 2 a 4 do art. 22.º e o art. 24.º com efeitos nessa
data, e o subsídio social de desemprego acaba. Quem já o recebe nessa data
mantém-no até ao fim do período (art. 61.º n.º 2 do Decreto-Lei n.º 166/2026); um
pedido ainda pendente nessa data não fica claramente abrangido — pergunte à
Segurança Social. O sucessor é a majoração por desemprego (art. 27.º do Decreto-Lei
n.º 166/2026) dentro da nova prestação social única (PSU), uma prestação do agregado
sujeita a condição de recursos (art. 8.º n.º 1 do mesmo decreto-lei):
a majoração completa a PSU do agregado até 80 % do IAS, só
nos primeiros seis meses da PSU e — se não houve antes subsídio de desemprego —
só com 120 dias de trabalho por conta de outrem nos 12 meses anteriores ao
desemprego. A própria PSU depende ainda das condições gerais do art. 8.º do mesmo
decreto-lei, entre elas limites de rendimentos e de património. Os prazos de garantia, montantes e períodos do subsídio de desemprego
que esta ferramenta calcula não mudam. A saída já avisa, e há uma verificação que
falha se deixar de avisar. **Declare a data** (`--data-desemprego`): a partir de
2026-12-31 a saída diz que o subsídio social foi revogado e aponta antes a majoração da
PSU, com as condições dela. **Sem data**, uma corrida desse dia em diante não adivinha:
onde a resposta depende do subsídio social, a saída pede a data e diz porquê. O resto não
muda. A ferramenta não calcula a PSU nem verifica as condições dela.

## O que se recusa a calcular

| Facto | Porquê | Artigo |
|---|---|---|
| trabalhador independente | o diploma cobre trabalhadores **por conta de outrem** | 8.º n.º 1 |
| não reside em Portugal | a titularidade exige residência em território nacional | 8.º n.º 1 |
| ex-pensionista de invalidez | montantes e data de início próprios | 8.º n.º 3 |
| subsídio parcial | regime autónomo de cálculo | 33.º |
| saída voluntária sem justa causa | sem desemprego involuntário não há direito — **mas a resolução com justa causa É involuntária, e também a denúncia pelo trabalhador com o estatuto de vítima de violência doméstica (art. 9.º n.º 7)** | 9.º n.º 6 |
| despedimento imputável sem acção judicial | a presunção só opera com prova da acção | 9.º n.º 2 |
| subsídio **social** (condição de recursos) | a escala de equivalência do DL 70/2010 não está capturada | 24.º n.º 2 |

Um facto declara-se com `--facto CHAVE` (`--recusas` lista as chaves) ou em
`factos` no JSON de `--caso`.

**Cidadãos estrangeiros:** residir em Portugal não chega. O art. 8.º n.º 2 exige
ainda título válido de residência, o recibo do pedido de renovação ou outro dos
títulos que enumera. O motor assume que o tem; não pergunta.

Uma ferramenta que responde a tudo está a mentir sobre alguma coisa.

## Como se sabe que está certo

Não por a suite estar verde. Por ela **saber ficar vermelha**:

```bash
python scripts/oracle.py --crosscheck      # 108960 combinações, dois caminhos independentes
python scripts/oracle.py --mutation-test   # repõe a majoração morta de 2012/13 e exige vermelho
python scripts/oracle.py --blind-spots     # o que este motor NÃO cobre
python scripts/sweep.py --self-test        # prova que o gate sabe falhar e voltar a passar
python scripts/mutants.py                  # mutantes contra os invariantes de produto
python scripts/sweep.py                    # 40 verificações
python scripts/offline_audit.py            # prova estática: sem caminho de importação para a rede
```

- **Duas implementações independentes.** O motor faz `(R/360) × 0,65 × 30`; o
  oráculo faz `(R/12) × 0,65` e **nunca divide por 360**. A duração é resolvida
  por procura em fronteiras ordenadas em vez de varrimento de tabela.
  *Limite honesto:* são algebricamente equivalentes, por isso apanham erros de
  transcrição e de arredondamento, **não** erros de leitura da lei.
- **Uma verificação que fica vermelha sozinha a 1 de Janeiro.** O IAS e a RMMG
  mudam todos os anos; o gate falha quando o ano das constantes fica para trás.
- **A majoração morta está registada como morta.** As majorações de 10 % das Leis
  66-B/2012 e 83-C/2013 aparecem como *Notas* ao art. 28.º na versão consolidada do
  DR e são fáceis de confundir com direito vigente. Repô-las inflacionaria tudo em
  10 % — é esse o mutante do `--mutation-test`.
- **Invariantes de produto**: rotular sempre o valor como limite superior, com as
  condições de que isso depende (art. 28.º-A, RMMG por confirmar); dizer sempre
  que a duração pode ser **menor** — e, com uma prestação anterior declarada, que
  pode ser **maior** pelo art. 37.º n.º 5, que não é modelado; sem os
  anos de carreira, dizer que pode ser **maior** em vez de lhe chamar limite
  superior; nunca prometer um montante; declarar sempre que a estimativa assume desemprego involuntário nos termos do art. 9.º; explicar sempre a janela
  de R do art. 28.º n.º 4; encaminhar sempre quem falha o prazo para o subsídio
  social ou, desde 2026-12-31, para a majoração da PSU, pedindo a data se faltar; avisar sempre que o art. 36.º n.º 1 conta desde o **requerimento**;
  declarar uma prestação anterior **nunca alonga** a duração, e encurta-a quando o
  art. 37.º n.º 3 o manda. Cada um tem um mutante que prova que a verificação morde.

## Totalmente offline — por estrutura, não por promessa

Zero dependências, zero chamadas de rede, zero telemetria. Quem usa isto está a
introduzir o seu histórico salarial enquanto está desempregado — um perfil de
vulnerabilidade financeira. Nada disso sai da máquina. O `offline_audit.py` prova que não há caminho de
importação nem de chamada para a rede, e o CI volta a correr **todo o gate com a
camada de sockets desligada** — a prova dinâmica, não só a estática. Com
precisão: a auditoria da AST não é uma sandbox e não travaria um contribuidor
malicioso determinado; o trabalho de CI e a leitura de cada PR são os controlos
reais. Ver [`SECURITY.md`](SECURITY.md).

## Fontes

- **DL n.º 220/2006, versão CONSOLIDADA** — arts. 8.º, 9.º, 21.º, 22.º, 23.º, 24.º, 28.º,
  29.º, 30.º, 35.º, 36.º, 37.º, 38.º, capturados verbatim em
  [`assets/law/`](assets/law/). Fonte: **Diário da República**, a fonte oficial —
  não uma compilação privada.
- **DL n.º 166/2026, de 13 de agosto** — excertos dos arts. 8.º, 27.º, 49.º, 61.º, 62.º e
  63.º, na mesma pasta: o fim do subsídio social e a majoração da PSU.
- **IAS 2026: 537,13 €** — Portaria n.º 480-A/2025/1, de 30 de dezembro.
- **RMMG 2026: 920,00 €** — Decreto-Lei n.º 139/2025, de 29 de dezembro.
- **Art. 28.º-A** (aditado pelo DL n.º 119/2021) — **citado, não capturado**.

A versão consolidada não é um detalhe: este diploma foi alterado mais de uma dezena
de vezes, e os prazos de garantia, os montantes e os períodos de concessão foram
todos mexidos.

## Relacionados

- **[porreceber](https://github.com/yeer0s/porreceber)** — aquela dívida antiga ainda pode ser cobrada?
- **[AoCentimo](https://github.com/yeer0s/AoCentimo)** — motor de IRS português
- **[recibosegarantia](https://github.com/yeer0s/recibosegarantia)** — recibos, QR e-Fatura, garantias

## Licença

MIT — ver [`LICENSE`](LICENSE). Sem modificações, sem restrições adicionais.

## Apoiar

Livre e MIT, para sempre. Se ajudou numa semana má:

☕ [Buy me a coffee](https://buymeacoffee.com/letsmoweis) · [Ko-fi](https://ko-fi.com/letsmowei)

Construído a par do **[mowei.pt](https://mowei.pt)** — comparação de energia,
telecomunicações, seguros, banca e mais.
