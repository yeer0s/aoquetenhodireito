#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate do aoquetenhodireito. Falha fechado.

REGRA DA CASA: um check que nunca foi visto a ficar VERMELHO nao e um check, e um
enfeite. Prove-o com `--self-test` e com `scripts/mutants.py`.
"""

import argparse
import contextlib
import datetime as _dt
import io
import json
import os
import re
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)

import desemprego  # noqa: E402
import oracle      # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

RESULTS = []

# Um caso sem data do desemprego depende do dia da corrida (DL 166/2026, art. 63.o). Nenhum
# check usa o relogio para o correr: passa `hoje`, e corre os DOIS lados da fronteira, para
# dar o mesmo em qualquer dia. As datas estao escritas aqui, e nao lidas do motor, para que
# muda-las la fique vermelho.
VESPERA, FIM_DO_SOCIAL = _dt.date(2026, 12, 30), _dt.date(2026, 12, 31)
DOIS_LADOS = (VESPERA, FIM_DO_SOCIAL)


def check(nome, ok, detalhe=""):
    RESULTS.append((nome, bool(ok), detalhe))
    return bool(ok)


def _ler(*p):
    with io.open(os.path.join(_ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


def correr(hoje=None):
    del RESULTS[:]
    const = desemprego.carregar_constantes()
    golden = json.loads(_ler("assets", "golden-cases.json"))
    lei = _ler("assets", "law", "dl-220-2006.md")
    lei166 = _ler("assets", "law", "dl-166-2026.md")
    hoje = hoje or _dt.date.today()

    # Os casos dourados foram derivados a mao com o IAS e a RMMG de um ano: correm
    # contra esses valores, fixos no proprio ficheiro, e com um `hoje` desse ano. Assim
    # actualizar assets/constantes.json nao obriga a refazer a aritmetica deles. A taxa
    # do art. 28.o NAO e fixada: continua a vir do ficheiro vivo, e corrompe-la la
    # continua a por os dourados a vermelho. So os checks golden-* usam isto; todos os
    # outros leem `const`, o ficheiro vivo.
    const_golden = dict(const, **golden["constantes_fixas"])
    hoje_golden = _dt.date.fromisoformat(golden["hoje_fixo"])

    def _casos_nos_dois_lados():
        """Cada caso dourado com as constantes vivas, corrido na vespera e no dia."""
        for c in golden["cases"]:
            for dia in DOIS_LADOS:
                yield ("%s corrido a %s" % (c["id"], dia), c["caso"], dia,
                       desemprego.analisar(c["caso"], const, hoje=dia))

    # ---- 1. o estatuto existe ---------------------------------------------
    precisos = ["8.º", "9.º", "21.º", "22.º", "23.º", "24.º", "28.º", "29.º", "30.º",
                "35.º", "36.º", "37.º", "38.º"]
    precisos166 = ["8.º", "27.º", "49.º", "61.º", "62.º", "63.º"]
    faltam = [a for a in precisos if ("### Artigo %s" % a) not in lei]
    faltam += ["DL 166/2026 " + a for a in precisos166
               if ("### Artigo %s " % a) not in lei166]
    # O cabecalho de cada captura tem de listar esses mesmos artigos.
    for rotulo, texto, artigos in (("DL 220/2006", lei, precisos),
                                   ("DL 166/2026", lei166, precisos166)):
        lista = re.search(r"\| Artigos capturados \|([^|\n]+)\|", texto)
        listados = re.findall(r"\d+\.º", lista.group(1)) if lista else []
        faltam += ["cabecalho do %s: %s" % (rotulo, a) for a in artigos if a not in listados]
    # Um artigo que uma porta de recusa cita tem de estar capturado OU declarado
    # como nao capturado no cabecalho da captura.
    linha = re.search(r"Artigos citados mas NÃO capturados \|([^|\n]+)\|", lei)
    declarados = set(re.findall(r"\d+\.º", linha.group(1))) if linha else set()
    # Os do DL 166/2026 procuram-se na captura DELE: o art. 8.o dos dois diplomas nao e o
    # mesmo, e o numero igual no DL 220/2006 nao pode servir de prova.
    do_166 = re.compile(r"(\d+\.o)(?: n\.o \d+)? do Decreto-Lei n\.o 166/2026")
    citados, citados166 = set(), set()
    for r in desemprego.RECUSAS:
        porta = r[2] + " " + r[3]
        citados166.update(a.replace(".o", ".º") for a in do_166.findall(porta))
        citados.update(a.replace(".o", ".º")
                       for a in re.findall(r"\d+\.o", do_166.sub("", porta)))
    orfaos = sorted(a for a in citados
                    if ("### Artigo %s " % a) not in lei and a not in declarados)
    orfaos += sorted("DL 166/2026 " + a for a in citados166
                     if ("### Artigo %s " % a) not in lei166)
    check("lei-artigos-capturados", not faltam and not orfaos,
          "faltam: %s; citados sem captura nem declaracao: %s" % (faltam, orfaos))

    check("lei-e-versao-consolidada",
          "consolidada" in lei.lower() and "2006-34533075" in lei,
          "a versao original tem prazos e montantes revogados")

    # Frases sem as quais o motor estaria a implementar um artigo que nao tem.
    ancoras = {
        "21.º": "o dia imediatamente subsequente àquele em que se verificou a cessação do "
                "contrato de trabalho",
        "22.º": "360 dias de trabalho por conta de outrem",
        "23.º": "não são considerados para efeitos de prazo de garantia em nova situação de "
                "desemprego",
        "28.º": "igual a 65 % da remuneração de referência",
        "29.º": "duas vezes e meia o valor do indexante",
        "37.º": "150 dias",
    }
    sem = [a for a, f in ancoras.items() if f not in lei]
    # O mesmo para o que a saida diz da PSU e da revogacao do subsidio social.
    sem += ["DL 166/2026: " + f for f in (
        "O direito à PSU depende da verificação cumulativa",
        "agregado familiar serem inferiores ao valor da PSU",
        "O valor do património mobiliário do requerente e do seu agregado familiar não ser "
        "superior a 60 vezes o valor do IAS",
        "O valor dos bens móveis sujeitos a registo do requerente e do seu agregado familiar "
        "não ser superior a 60 vezes o valor do IAS",
        "ter decorrido, pelo menos, um ano, salvo se ao requerente tiver sido reconhecido o "
        "estatuto de vítima de violência doméstica",
        "2 - Aos titulares dos subsídios sociais de parentalidade e de desemprego é garantida "
        "a continuidade do direito",
        "diferença entre 80 % do IAS e o montante global da PSU",
        "prazo de garantia de 120 dias de trabalho por conta de outrem",
        "exclusivamente durante os primeiros seis meses de atribuição da PSU",
        "não é acumulável com outras majorações previstas no presente decreto-lei, nem com "
        "subsídios de idêntica natureza atribuídos por outro regime de proteção social de "
        "inscrição obrigatória, por referência ao mesmo beneficiário da majoração",
        "os n.os 2, 3 e 4 do artigo 22.º, os artigos 24.º, 30.º e 31.º",
        "produz efeitos a 31 de dezembro de 2026") if f not in lei166]
    check("lei-ancoras-verbatim-presentes", not sem, "sem ancora: %s" % sem)

    # ---- 2. constantes ------------------------------------------------------
    # O check que fica vermelho sozinho em 1 de Janeiro. Um motor de apoios
    # sociais com o IAS do ano passado devolve numeros errados com toda a
    # confianca, e ninguem se lembra de o actualizar sem a suite a gritar.
    # O ano de CADA constante conta, nao so o do cabecalho.
    ano = const["_meta"]["ano_vigente"]
    desalinhados = [k for k in ("IAS", "RMMG") if const[k].get("ano") != ano]
    check("constantes-do-ano-corrente", ano >= hoje.year and not desalinhados,
          "constantes de %s, hoje e %s - actualize IAS e RMMG; de outro ano: %s"
          % (ano, hoje.year, desalinhados))

    check("constantes-tem-fonte",
          all(const[k].get("fonte") for k in ("IAS", "RMMG")),
          "um valor sem diploma que o fixe e um numero inventado")

    ias, rmmg = const["IAS"]["valor"], const["RMMG"]["valor"]
    d = const["derivados"]
    erros = []
    for chave, esperado in (("tecto_mensal_2_5_IAS", 2.5 * ias),
                            ("piso_mensal_1_IAS", ias),
                            ("piso_majorado_1_15_IAS", 1.15 * ias),
                            ("limiar_condicao_recursos_80pc_IAS", 0.8 * ias),
                            ("majoracao_diaria_por_filho", 0.10 * rmmg / 30.0)):
        if abs(d[chave] - round(esperado, 2)) > 0.005:
            erros.append("%s: %s != %.2f" % (chave, d[chave], esperado))
    check("derivados-batem-certo-com-IAS-e-RMMG", not erros, "; ".join(erros))

    check("majoracoes-mortas-registadas",
          any(m["estado"] == "NAO VIGENTE" for m in const["majoracoes_nao_vigentes"]),
          "as majoracoes de 10 % de 2012/2013 aparecem como Notas no DR e sao "
          "faceis de repor por engano")

    # ---- 3. dois caminhos ---------------------------------------------------
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok_cross = oracle.crosscheck(const)
    check("dual-path-concorda", ok_cross, buf.getvalue().strip()[-200:])

    # ---- 4. casos dourados --------------------------------------------------
    f_est, f_mont, f_dur, f_rec, f_txt = [], [], [], [], []
    for c in golden["cases"]:
        # Um caso sobre o dia da corrida traz o seu proprio `hoje`.
        dia = _dt.date.fromisoformat(c["hoje"]) if "hoje" in c else hoje_golden
        out = desemprego.analisar(c["caso"], const_golden, hoje=dia)
        e = c["esperado"]
        if out["estado"] != e["estado"]:
            f_est.append("%s: %s != %s" % (c["id"], out["estado"], e["estado"]))
        if "montante_mensal" in e:
            got = out.get("montante", {}).get("montante_mensal")
            if got is None or abs(got - e["montante_mensal"]) > 0.005:
                f_mont.append("%s: %s != %s" % (c["id"], got, e["montante_mensal"]))
        if "dias_total" in e:
            got = out.get("duracao", {}).get("dias_total")
            if got != e["dias_total"]:
                f_dur.append("%s: %s != %s" % (c["id"], got, e["dias_total"]))
        rec = sorted(r["chave"] for r in out["recusas"])
        if rec != sorted(c["recusas_esperadas"]):
            f_rec.append("%s: %s != %s" % (c["id"], rec, sorted(c["recusas_esperadas"])))
        blob = json.dumps(out, ensure_ascii=False)
        falta = [s for s in c["deve_conter"] if s not in blob]
        if falta:
            f_txt.append("%s: falta %s" % (c["id"], falta))
        # O que a saida NAO pode dizer, e o que um CAMPO concreto tem de dizer (em
        # toda a saida, um passo intermedio satisfaria a exigencia sobre o aviso).
        sobra = [s for s in c.get("nao_pode_conter", []) if s in blob]
        if sobra:
            f_txt.append("%s: nao pode conter %s" % (c["id"], sobra))
        for campo, exigidos in sorted(c.get("deve_conter_em", {}).items()):
            em_falta = [s for s in exigidos if s not in out.get(campo, "")]
            if em_falta:
                f_txt.append("%s: falta em %s: %s" % (c["id"], campo, em_falta))

    check("golden-estado", not f_est, "; ".join(f_est))
    check("golden-montante", not f_mont, "; ".join(f_mont))
    check("golden-duracao", not f_dur, "; ".join(f_dur))
    check("golden-recusas-conjunto-exacto", not f_rec, "; ".join(f_rec))
    check("golden-cita-o-que-tem-de-citar", not f_txt, "; ".join(f_txt))

    # ---- 5. invariantes de produto -----------------------------------------
    # Estes nao sao sobre aritmetica. Sao sobre o que uma pessoa sem rendimento le.

    # (a) Um valor apresentado como certo, quando o art. 29.o n.os 2-3 pode
    #     reduzi-lo, faz alguem assinar uma renda que nao vai conseguir pagar.
    #     Exige-se o texto e a citacao, nao a presenca da chave: um aviso vazio falha.
    def _sem_texto(chave, *exigidos):
        maus = []
        for rotulo, _, _, out in _casos_nos_dois_lados():
            if out["estado"] == "TEM_DIREITO" and \
                    not all(x in out.get(chave, "") for x in exigidos):
                maus.append(rotulo)
        return maus

    sem_tecto = _sem_texto("este_valor_e_um_limite_superior",
                           "LIMITE SUPERIOR", "art. 29.o", "28.o-A")
    #     Quem tem direito aos 10 % do art. 28.o-A tem de saber que os tem de pedir.
    sem_28a = _sem_texto("majoracao_art_28_A", "28.o-A", "montante diario e majorado em 10 %",
                         "requerimento")
    #     RMMG negada (false) nao e RMMG sem resposta: nenhuma nota de que pode subir.
    negada = json.dumps([desemprego.analisar(
        {"idade": 35, "dias_trabalho_24m": 720, "meses_com_registo": 24,
         "remuneracao_total_12m": 11040, "remuneracoes_atingem_rmmg": False}, const, hoje=dia)
        for dia in DOIS_LADOS], ensure_ascii=False)
    nota_a_mais = [s for s in ("sobe ate", "--atinge-rmmg") if s in negada]
    check("valor-sempre-rotulado-como-limite-superior",
          not sem_tecto and not sem_28a and not nota_a_mais,
          "sem rotulo: %s; sem aviso do art. 28.o-A: %s; RMMG negada mas a saida diz: %s"
          % (sem_tecto, sem_28a, nota_a_mais))

    # (b) Nunca prometer. O motor estima; quem decide e a Seguranca Social.
    promessa = re.compile(r"vai receber|ira receber|ir[aá] receber|tem garantido|"
                          r"garantimos|receber[aá] \d", re.I)
    maus = [rotulo for rotulo, _, _, out in _casos_nos_dois_lados()
            if promessa.search(json.dumps(out, ensure_ascii=False))]
    check("nunca-promete-um-valor", not maus, "casos: %s" % maus)

    # (c) Falhar o prazo de garantia NAO pode ser um beco sem saida: o art. 22.o
    #     n.os 2 e 3 abre o subsidio social com 180 ou 120 dias. Quem parar de ler
    #     perde uma prestacao a que pode ter direito.
    #     Para desemprego a partir de 31-12-2026 essa porta foi revogada (DL 166/2026):
    #     a saida tem de apontar a PSU, e NAO pode apontar os prazos revogados.
    #     Sem data, corrido desse dia em diante, nao se sabe qual das duas vale: a saida
    #     pede a data, diz porque, e nao afirma que o desemprego e posterior.
    def _regime(caso, dia):
        data = caso.get("data_desemprego")
        if data is None:
            return "sem data" if dia >= FIM_DO_SOCIAL else "antes"
        return "depois" if data >= FIM_DO_SOCIAL.isoformat() else "antes"

    exigido = {
        "antes": ("180 dias", "120 dias"),
        "depois": ("REVOGADO", "que declarou", "MAJORACAO POR DESEMPREGO", "PSU",
                   "art. 27.o", "120 dias"),
        "sem data": ("FALTA A DATA DO DESEMPREGO", "--data-desemprego", "REVOGOU", "166/2026",
                     "31-12-2026", "MAJORACAO POR DESEMPREGO", "PSU", "art. 27.o")}
    proibido = {
        "antes": ("FALTA A DATA",),
        "depois": ("180 dias", "art. 24.o", "FALTA A DATA"),
        "sem data": ("180 dias", "art. 22.o n.o 2", "art. 24.o", "caducidade", "que declarou",
                     "nao e anterior")}
    becos, vistos = [], set()
    for rotulo, caso, dia, out in _casos_nos_dois_lados():
        if out["estado"] == "NAO_CUMPRE_PRAZO_DE_GARANTIA":
            t, regime = out["o_que_isto_significa"], _regime(caso, dia)
            vistos.add(regime)
            if not all(s in t for s in exigido[regime]) or any(
                    s in t for s in proibido[regime]):
                becos.append("%s (%s)" % (rotulo, regime))
    #     Os tres regimes tem de existir no corpus: sem eles nada disto corre.
    becos += ["sem caso dourado: %s" % r for r in sorted(set(exigido) - vistos)]
    check("falhar-o-prazo-encaminha-para-o-social", not becos, "casos: %s" % becos)

    # (c2) O DL 166/2026 revoga o art. 22.o n.os 2-4 e o art. 24.o com efeitos a
    #      31-12-2026 (sucessor: art. 27.o desse decreto-lei, PSU). Encaminhar para
    #      o subsidio social sem o dizer sobrestima o direito - a direccao perigosa.
    sem_aviso = []
    for rotulo, _, _, out in _casos_nos_dois_lados():
        if out["estado"] == "NAO_CUMPRE_PRAZO_DE_GARANTIA":
            t = out["o_que_isto_significa"]
            if "166/2026" not in t or "31-12-2026" not in t:
                sem_aviso.append(rotulo)
    #      Com data declarada, a fronteira e a data do desemprego, e so ela: a vespera da
    #      exactamente a saida de um caso sem data corrido antes do fim, e o dia 31 ja nao.
    for rotulo, caso in (
            ("menos de 360 dias", {"idade": 35, "dias_trabalho_24m": 200,
                                   "meses_com_registo": 8, "remuneracao_total_12m": 8000}),
            ("condicao_de_recursos", {"factos": {"condicao_de_recursos": True}})):
        sem_data, vespera, dia = [
            desemprego.analisar(dict(caso, **extra), const_golden, hoje=hoje_golden)
            for extra in ({}, {"data_desemprego": "2026-12-30"},
                          {"data_desemprego": "2026-12-31"})]
        if vespera != sem_data:
            sem_aviso.append("%s: 2026-12-30 difere de um caso sem data" % rotulo)
        if dia == sem_data:
            sem_aviso.append("%s: 2026-12-31 igual a um caso sem data" % rotulo)
        #  O dia da corrida so conta sem data: na vespera ainda o texto de sempre, no dia 31
        #  um terceiro texto, que nao e o de nenhuma das duas datas.
        for dia_corrida in DOIS_LADOS:
            for data, saida in (("2026-12-30", vespera), ("2026-12-31", dia)):
                if desemprego.analisar(dict(caso, data_desemprego=data), const_golden,
                                       hoje=dia_corrida) != saida:
                    sem_aviso.append("%s: com data %s, a saida muda com o dia da corrida"
                                     % (rotulo, data))
        na_vespera, no_dia = [desemprego.analisar(caso, const_golden, hoje=d)
                              for d in DOIS_LADOS]
        if na_vespera != sem_data:
            sem_aviso.append("%s: sem data, corrido a 2026-12-30, ja mudou" % rotulo)
        if no_dia in (sem_data, vespera, dia):
            sem_aviso.append("%s: sem data, corrido a 2026-12-31, nao pede a data" % rotulo)
    #      ...e so muda o que depende do subsidio social: o resto e igual nos dois lados.
    for c in golden["cases"]:
        antes, depois = [desemprego.analisar(c["caso"], const_golden, hoje=d)
                         for d in DOIS_LADOS]
        social = c["caso"].get("data_desemprego") is None and (
            c["esperado"]["estado"] == "NAO_CUMPRE_PRAZO_DE_GARANTIA"
            or "condicao_de_recursos" in c["recusas_esperadas"])
        if (antes != depois) != social:
            sem_aviso.append("%s: %s com o dia da corrida"
                             % (c["id"], "devia mudar" if social else "muda"))
    check("falhar-o-prazo-avisa-o-fim-do-social", not sem_aviso,
          "casos: %s" % sem_aviso)

    # (d) O art. 36.o n.o 1 conta desde o REQUERIMENTO. Nao avisar custa dinheiro
    #     real por cada dia de atraso.
    sem_prazo = _sem_texto("prazos_a_nao_perder", "36.o n.o 1", "REQUERIMENTO")
    check("avisa-que-conta-desde-o-requerimento", not sem_prazo, "casos: %s" % sem_prazo)

    # (d2) O art. 8.o n.o 1 condiciona a titularidade a cessacao "nos termos do
    #      artigo 9.o", e o motor nao pergunta como o contrato cessou quando e
    #      usado pela linha de comandos simples. Afirmar direito sem enunciar essa
    #      condicao e afirmar de mais.
    sem_assuncao = []
    for rotulo, _, _, out in _casos_nos_dois_lados():
        if out["estado"] != "TEM_DIREITO":
            continue
        t = out.get("esta_estimativa_assume", "")
        if not t or "9." not in t:
            sem_assuncao.append(rotulo)
    check("declara-a-assuncao-de-involuntariedade", not sem_assuncao,
          "casos: %s" % sem_assuncao)

    # (d3) A duracao tambem e um limite superior: sem historico declarado o art.
    #      37.o n.o 3 nao se aplica, e o art. 36.o n.o 5 nunca e modelado. Estava
    #      declarado nos documentos e ausente da saida que o utilizador le.
    sem_cav_dur = _sem_texto("a_duracao_tambem_pode_ser_menor", "36.o n.o 5")
    #      Mas sem os anos de carreira falta o acrescimo do art. 37.o n.o 2: 540 dias
    #      podem ser 720, e chamar-lhes limite superior e falso.
    rotulo_errado = []
    for anterior, dia in ((a, d) for a in (None, False) for d in DOIS_LADOS):
        for anos, dias_esperados in ((None, 540), (20, 720)):
            out = desemprego.analisar(
                {"idade": 45, "dias_trabalho_24m": 720, "meses_com_registo": 60,
                 "remuneracao_total_12m": 16800, "anos_carreira_ultimos_20": anos,
                 "beneficio_anterior": anterior}, const, hoje=dia)
            t = out.get("a_duracao_tambem_pode_ser_menor", "")
            if anos is None:
                certo = ("limite superior" not in t and "pode ser MAIOR" in t
                         and "--anos-carreira-20" in t and "pode ser MENOR" in t)
            else:
                certo = "limite superior" in t and "--anos-carreira-20" not in t
            if not certo or out.get("duracao", {}).get("dias_total") != dias_esperados:
                rotulo_errado.append("anos=%s anterior=%s" % (anos, anterior))
    #      E a frase principal nao diz "0 dias" do que nao foi declarado. Um 0 declarado,
    #      ou um acrescimo do n.o 3 sem o total de anos, continua a ser dito.
    sem_decl = "sem acrescimo: anos de carreira nao declarados; pode ser MAIOR"
    for extra, frase in (
            ({}, sem_decl),
            ({"anos_carreira_ultimos_20": 0},
             "mais 0 dias de acrescimo pelo n.o 2 (0 quinquenios de carreira)"),
            ({"beneficio_anterior": True, "meses_com_registo_apos_anterior": 24,
              "anos_carreira_apos_anterior": 10},
             "mais 90 dias de acrescimo pelo n.o 2 (2 quinquenios de carreira)")):
        for dia in DOIS_LADOS:
            t = desemprego.analisar(
                dict({"idade": 45, "dias_trabalho_24m": 720, "meses_com_registo": 240,
                      "remuneracao_total_12m": 11040}, **extra),
                const, hoje=dia)["o_que_isto_significa"]
            if frase not in t or (sem_decl in t) == ("dias de acrescimo" in t):
                rotulo_errado.append("frase do acrescimo com %s" % sorted(extra.items()))
    #      O mesmo no bloco DURACAO e no JSON: nulo e "nao calculado", 0 e um zero contado.
    #      E no n.o 4 sem o total de anos: um acrescimo positivo fica, um zero e "nao
    #      calculado" no bloco, no JSON e no resumo. O total de dias nunca muda.
    hist = {"beneficio_anterior": True, "meses_com_registo_apos_anterior": 24}
    n4 = dict(hist, retomou_nos_primeiros_6_meses=True, meses_considerados_no_anterior=30,
              anos_considerados_no_anterior=10)
    zero_n4 = "os anos do n.o 4 nao foram somados"
    for extra, acr, quinq, bloco, resumo in (
            ({}, None, None, "acrescimo: NAO CALCULADO", sem_decl),
            ({"beneficio_anterior": False}, None, None, "acrescimo: NAO CALCULADO", sem_decl),
            ({"anos_carreira_ultimos_20": 0}, 0, 0, "acrescimo:   0 dias", "mais 0 dias"),
            (dict(hist, anos_carreira_apos_anterior=4), 0, 0, "acrescimo:   0 dias",
             "mais 0 dias"),
            (dict(n4, anos_carreira_apos_anterior=4), None, None,
             "total de anos dos ultimos 20 nao declarado", zero_n4),
            (dict(n4, anos_carreira_apos_anterior=10), 90, 2, "acrescimo:  90 dias",
             "mais 90 dias"),
            (dict(n4, anos_carreira_apos_anterior=4, anos_carreira_ultimos_20=4), 0, 0,
             "acrescimo:   0 dias", "mais 0 dias")):
        for dia in DOIS_LADOS:
            out = desemprego.analisar(
                dict({"idade": 45, "dias_trabalho_24m": 720, "meses_com_registo": 240,
                      "remuneracao_total_12m": 11040}, **extra), const, hoje=dia)
            d, t = out["duracao"], out["o_que_isto_significa"]
            impresso = desemprego._render(out)
            certo = (d["acrescimo_dias"] == acr and d["quinquenios_contados"] == quinq
                     and d["dias_total"] == 540 + (acr or 0)
                     and bloco in impresso and resumo in t
                     and ("acrescimo: NAO CALCULADO" in impresso) == (acr is None)
                     and ("mais 0 dias" in t) == (resumo == "mais 0 dias"))
            if resumo == zero_n4:
                certo = certo and "pode ser MAIOR" in t and any(
                    "o acrescimo real pode ser MAIOR" in a for a in out["avisos"])
            if not certo:
                rotulo_errado.append("bloco, JSON ou resumo do acrescimo com %s"
                                     % sorted(extra.items()))
    check("duracao-tambem-rotulada-como-limite-superior",
          not sem_cav_dur and not rotulo_errado,
          "casos: %s; rotulo errado: %s" % (sem_cav_dur, rotulo_errado))

    # (d4) A janela de R (art. 28.o n.o 4) tem de aparecer na saida. Quem somar
    #      "os ultimos 12 meses de vencimento" com uma compensacao por cessacao
    #      sobrestima R - e portanto o montante - sem nada o avisar.
    sem_R = _sem_texto("o_que_conta_para_R", "28.o n.o 4", "12 MESES CIVIS")
    check("explica-a-janela-de-R", not sem_R, "casos: %s" % sem_R)

    # (d5) O tecto de 4 quinquenios do art. 37.o n.o 2. Uma carreira de 40 anos nao
    #      pode dar mais dias do que uma de 20: a janela e de 20 anos.
    excesso = []
    for idade in (25, 35, 45, 55):
        tecto = sum(desemprego.periodo_concessao(idade, 24, 20)[:2])
        for anos in (21, 25, 30, 40):
            v = sum(desemprego.periodo_concessao(idade, 24, anos)[:2])
            if v != tecto:
                excesso.append("idade=%d anos=%d -> %d (tecto %d)" % (idade, anos, v, tecto))
        _, _, _, q, _ = desemprego.periodo_concessao(idade, 24, 40)
        if q > 4:
            excesso.append("idade=%d: %d quinquenios, maximo legal 4" % (idade, q))
    check("acrescimo-limitado-a-4-quinquenios", not excesso, "; ".join(excesso))

    # (d6) Art. 37.o n.os 3-4. Tres invariantes de COMPORTAMENTO, mais uma porta.
    #      Nenhum repete a aritmetica do motor: dizem o que um historico declarado
    #      pode e nao pode fazer ao numero que uma pessoa le.
    def _dias(idade, meses, anos, h):
        return desemprego.duracao(idade, meses, anos, h)["dias_total"]

    #   (i) Declarar uma prestacao anterior NUNCA pode dar mais dias do que o
    #       calculo bruto: os n.os 3-4 so escolhem PARTES do registo declarado.
    alonga = []
    for idade in (25, 35, 45, 55):
        for meses, anos in ((10, 0), (20, 10), (30, 20), (60, 12)):
            bruto = _dias(idade, meses, anos, {})
            for m_apos, a_apos in ((0, 0), (14, 4), (24, 9), (40, 25)):
                h = {"beneficio_anterior": True,
                     "meses_com_registo_apos_anterior": m_apos,
                     "anos_carreira_apos_anterior": a_apos}
                for extra in ({}, {"retomou_nos_primeiros_6_meses": True,
                                   "meses_considerados_no_anterior": 40,
                                   "anos_considerados_no_anterior": 16}):
                    v = _dias(idade, meses, anos, dict(h, **extra))
                    if v > bruto:
                        alonga.append("idade=%d meses=%d anos=%d h=%s -> %d > bruto %d"
                                      % (idade, meses, anos, sorted(dict(h, **extra).items()),
                                         v, bruto))
    check("art-37-3-nunca-alonga-a-duracao", not alonga, "; ".join(alonga[:4]))

    #  (ii) ...e tem de ENCURTAR quando o registo posterior ao termo cai numa celula
    #       inferior ou em menos quinquenios. Sem isto, ignorar o n.o 3 passava (i).
    nao_encurta = []
    for idade in (25, 35, 45, 55):
        bruto = _dias(idade, 60, 20, {})
        for m_apos, a_apos in ((10, 20), (60, 4), (18, 9)):
            v = _dias(idade, 60, 20, {"beneficio_anterior": True,
                                      "meses_com_registo_apos_anterior": m_apos,
                                      "anos_carreira_apos_anterior": a_apos})
            if not v < bruto:
                nao_encurta.append("idade=%d apos=(%d,%d) -> %d, bruto %d"
                                   % (idade, m_apos, a_apos, v, bruto))
    check("art-37-3-encurta-quando-deve", not nao_encurta, "; ".join(nao_encurta[:4]))

    # (iii) Sem o facto, o numero e o de sempre e a saida NOMEIA a regra que o pode
    #       encurtar. Um silencio aqui e uma promessa de duracao sem ressalva.
    ausente = []
    for idade, meses, anos in ((25, 14, 2), (35, 24, 12), (55, 24, 20)):
        v = _dias(idade, meses, anos, {})
        if v != sum(desemprego.periodo_concessao(idade, meses, anos)[:2]):
            ausente.append("idade=%d: %d difere do calculo bruto" % (idade, v))
        for dia in DOIS_LADOS:
            out = desemprego.analisar({"idade": idade, "dias_trabalho_24m": 720,
                                       "meses_com_registo": meses,
                                       "remuneracao_total_12m": 16800,
                                       "anos_carreira_ultimos_20": anos}, const, hoje=dia)
            t = out.get("a_duracao_tambem_pode_ser_menor", "")
            if "37.o n.o 3" not in t or "--beneficio-anterior" not in t:
                ausente.append("idade=%d: a saida nao nomeia o art. 37.o n.o 3" % idade)
    check("art-37-3-ausente-igual-a-v1-e-avisa", not ausente, "; ".join(ausente))

    #  (iv) Declarar uma prestacao anterior SEM dizer quanto registo houve depois
    #       tem de rebentar: cair na contagem bruta seria usar a contagem que o n.o 3
    #       proibe, em silencio. O mesmo para um facto mal tipado.
    nao_rebentou = []
    base_caso = {"idade": 35, "dias_trabalho_24m": 720, "meses_com_registo": 24,
                 "remuneracao_total_12m": 16800, "anos_carreira_ultimos_20": 12}
    for extra in ({"beneficio_anterior": True},
                  {"beneficio_anterior": True, "meses_com_registo_apos_anterior": 10},
                  {"beneficio_anterior": "sim", "meses_com_registo_apos_anterior": 10,
                   "anos_carreira_apos_anterior": 1},
                  {"meses_com_registo_apos_anterior": 10}):
        for dia in DOIS_LADOS:
            try:
                desemprego.analisar(dict(base_caso, **extra), const, hoje=dia)
                nao_rebentou.append(sorted(extra))
            except ValueError:
                pass
    check("art-37-3-declarado-sem-contagem-rebenta", not nao_rebentou,
          "nao rebentou: %s" % nao_rebentou)

    # (e) Direccao do erro, testada em COMPORTAMENTO e nao declarada numa string:
    #     mais salario nunca pode dar menos subsidio, e mais carreira nunca pode
    #     dar menos dias. Sobrestimar um apoio e o erro que magoa aqui.
    viol = []
    for R in (6000, 12000, 20000, 40000, 100000):
        a = desemprego.montante_mensal(R, const)["montante_mensal"]
        b = desemprego.montante_mensal(R + 1200, const)["montante_mensal"]
        if b < a:
            viol.append("R=%d -> %.2f mas R=%d -> %.2f" % (R, a, R + 1200, b))
    for idade in (25, 35, 45, 55):
        for anos in (0, 5, 10, 15, 20):
            x = sum(desemprego.periodo_concessao(idade, 24, anos)[:2])
            y = sum(desemprego.periodo_concessao(idade, 24, anos + 5)[:2])
            if y < x:
                viol.append("idade=%d anos=%d -> %d mas anos=%d -> %d"
                            % (idade, anos, x, anos + 5, y))
    check("monotonia-salario-e-carreira", not viol, "; ".join(viol))

    # (f) Um facto de recusa desconhecido tem de REBENTAR. Um typo em
    #     "trabalhador_independente" nao pode virar uma estimativa normal.
    #     Toda a entrada impossivel da ValueError, nunca um numero.
    ok_caso = {"idade": 35, "dias_trabalho_24m": 720, "meses_com_registo": 24,
               "remuneracao_total_12m": 16800}
    impossiveis = [
        ("facto de recusa desconhecido",
         dict(ok_caso, factos={"trabalhador_independentee": True})),
        ("chave de topo mal escrita (facto)",
         dict(ok_caso, facto={"trabalhador_independente": True})),
        ("R = 0", dict(ok_caso, remuneracao_total_12m=0)),
        ("R negativo", dict(ok_caso, remuneracao_total_12m=-1200)),
        ("R = NaN", dict(ok_caso, remuneracao_total_12m=float("nan"))),
        ("R = infinito", dict(ok_caso, remuneracao_total_12m=float("inf"))),
        ("R em texto", dict(ok_caso, remuneracao_total_12m="16800")),
        ("R = true", dict(ok_caso, remuneracao_total_12m=True)),
        ("carreira = -1", dict(ok_caso, anos_carreira_ultimos_20=-1)),
        ("dias = -1", dict(ok_caso, dias_trabalho_24m=-1)),
        ("meses = -1", dict(ok_caso, meses_com_registo=-1)),
        ("idade = 0", dict(ok_caso, idade=0)),
        ("idade = 25.7", dict(ok_caso, idade=25.7)),
        ("idade = 121", dict(ok_caso, idade=121)),
        ("idade = 350", dict(ok_caso, idade=350)),
        ("idade = true", dict(ok_caso, idade=True)),
        ("facto com o texto 'nao'",
         dict(ok_caso, factos={"trabalhador_independente": "nao"})),
        ("RMMG com o texto 'nao'", dict(ok_caso, remuneracoes_atingem_rmmg="nao")),
        ("data que nao e AAAA-MM-DD", dict(ok_caso, data_desemprego="31/12/2026")),
        ("idade em falta", {k: v for k, v in ok_caso.items() if k != "idade"}),
    ]
    # Onde o montante nao chega a ser calculado, R = 0 passa; um R impossivel nao.
    curto = {"idade": 35, "dias_trabalho_24m": 45, "meses_com_registo": 2,
             "remuneracao_total_12m": 0}
    independente = dict(ok_caso, remuneracao_total_12m=0,
                        factos={"trabalhador_independente": True})
    for rotulo, caso in (("menos de 360 dias", curto), ("recusa", independente)):
        for R in (-1200, float("nan"), float("inf"), True, False):
            impossiveis.append(("R = %r com %s" % (R, rotulo),
                                dict(caso, remuneracao_total_12m=R)))
    nao_rebentaram = []
    for rotulo, caso_mau in impossiveis:
        for dia in DOIS_LADOS:
            try:
                desemprego.analisar(caso_mau, const, hoje=dia)
                nao_rebentaram.append(rotulo)
            except ValueError:
                pass
    # ...e o que e valido continua a passar.
    recusados_sem_razao = []
    for rotulo, caso_bom, estado in (
            ("carreira omitida", dict(ok_caso), "TEM_DIREITO"),
            ("meses = 0", dict(ok_caso, meses_com_registo=0), "TEM_DIREITO"),
            ("carreira = 0", dict(ok_caso, anos_carreira_ultimos_20=0), "TEM_DIREITO"),
            ("idade 35.0", dict(ok_caso, idade=35.0), "TEM_DIREITO"),
            ("idade = 1", dict(ok_caso, idade=1), "TEM_DIREITO"),
            ("idade = 120", dict(ok_caso, idade=120), "TEM_DIREITO"),
            ("facto a false", dict(ok_caso, factos={"trabalhador_independente": False}),
             "TEM_DIREITO"),
            ("R = 0 com menos de 360 dias", curto, "NAO_CUMPRE_PRAZO_DE_GARANTIA"),
            ("R = 0 com recusa", independente, "RECUSA")):
        for dia in DOIS_LADOS:
            try:
                if desemprego.analisar(caso_bom, const, hoje=dia)["estado"] != estado:
                    recusados_sem_razao.append(rotulo)
            except ValueError as e:
                recusados_sem_razao.append("%s (%s)" % (rotulo, e))
    check("facto-desconhecido-rebenta", not nao_rebentaram and not recusados_sem_razao,
          "nao rebentaram: %s; validos recusados: %s"
          % (nao_rebentaram, recusados_sem_razao))

    # (f2) A linha de comandos falha fechado: erro com mensagem, nunca um silencio nem
    #      um traceback.
    cli_falhas = []

    def _cli_em(dia, argv):
        so, se = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
                rc = desemprego.main(list(argv), hoje=dia)
        except SystemExit as x:
            rc = x.code
        except Exception as x:                       # um traceback e uma falha
            rc = "EXCEPCAO %s: %s" % (type(x).__name__, x)
        return rc, so.getvalue(), se.getvalue()

    def _cli(argv):
        """Para o que nao depende do subsidio social: igual nos dois lados da fronteira."""
        antes, depois = [_cli_em(dia, argv) for dia in DOIS_LADOS]
        if antes != depois:
            cli_falhas.append("%s: a saida muda com o dia da corrida" % (argv,))
        return antes

    def _json(texto):
        try:
            return json.loads(texto)
        except ValueError:
            return {}

    cli_base = ["--idade", "35", "--dias-trabalho-24m", "720",
                "--meses-com-registo", "24", "--remuneracao-total-12m", "16800"]

    rc, so, se = _cli(cli_base + ["--json"])
    if rc != 0 or _json(so).get("estado") != "TEM_DIREITO":
        cli_falhas.append("caso simples: rc=%r" % (rc,))
    # A saida impressa e outra lista de campos: o art. 28.o-A tem de la estar.
    rc, so, se = _cli(cli_base)
    if rc != 0 or "montante diario e majorado em 10 %" not in so:
        cli_falhas.append("a saida impressa omite o art. 28.o-A: rc=%r" % (rc,))
    # R = 0 so e erro quando ha montante a calcular; negativo e sempre erro.
    cli_curto = ["--idade", "35", "--dias-trabalho-24m", "45", "--meses-com-registo", "2"]
    cli_indep = cli_base[:6] + ["--facto", "trabalhador_independente"]
    for args, R, rc_certo, estado in (
            (cli_curto, "0", 0, "NAO_CUMPRE_PRAZO_DE_GARANTIA"),
            (cli_indep, "0", 0, "RECUSA"),
            (cli_base[:6], "0", 2, None),
            (cli_curto, "-1", 2, None),
            (cli_indep, "-1", 2, None)):
        for dia in DOIS_LADOS:
            rc, so, se = _cli_em(dia, args + ["--remuneracao-total-12m=" + R, "--json"])
            if rc != rc_certo or _json(so).get("estado") != estado:
                cli_falhas.append("R = %s com %s: rc=%r" % (R, args, rc))
    # Sem data, a saida IMPRESSA pede-a desde o dia 31, e so desde esse dia.
    for args in (cli_curto + ["--remuneracao-total-12m", "8000"],
                 cli_base + ["--facto", "condicao_de_recursos"]):
        for dia in DOIS_LADOS:
            rc, so, se = _cli_em(dia, args)
            if rc != 0 or ("FALTA A DATA DO DESEMPREGO" in so) != (dia == FIM_DO_SOCIAL):
                cli_falhas.append("pedido da data errado a %s com %s: rc=%r" % (dia, args, rc))

    with tempfile.TemporaryDirectory() as pasta:
        f_bom = os.path.join(pasta, "caso.json")
        f_mau = os.path.join(pasta, "estragado.json")
        # Com BOM, como o PowerShell do Windows grava.
        with io.open(f_bom, "w", encoding="utf-8-sig") as fh:
            fh.write(json.dumps(ok_caso))
        with io.open(f_mau, "w", encoding="utf-8") as fh:
            fh.write('{"idade": 35, ')
        rc, so, se = _cli(["--caso", f_bom, "--json"])
        if rc != 0 or _json(so).get("estado") != "TEM_DIREITO":
            cli_falhas.append("--caso valido: rc=%r" % (rc,))
        for solta in (["--idade", "0"], ["--atinge-rmmg"]):
            rc, so, se = _cli(["--caso", f_bom] + solta)
            if rc != 2 or "combinado com %s:" % solta[0] not in se:
                cli_falhas.append("--caso com %s nao deu erro: rc=%r" % (solta[0], rc))
        for f in (f_mau, os.path.join(pasta, "nao-existe.json")):
            rc, so, se = _cli(["--caso", f])
            if rc != 2 or so:
                cli_falhas.append("%s: rc=%r" % (os.path.basename(f), rc))

    for chave in sorted(desemprego.RECUSAS_POR_CHAVE):
        for dia in DOIS_LADOS:
            rc, so, se = _cli_em(dia, cli_base + ["--facto", chave, "--json"])
            got = _json(so)
            if rc != 0 or got.get("estado") != "RECUSA" or \
                    [r["chave"] for r in got.get("recusas", [])] != [chave]:
                cli_falhas.append("--facto %s nao recusa: rc=%r" % (chave, rc))

    # Sem o total de anos, o n.o 4 nao soma anos: com ou sem retoma sao 660 dias.
    for retoma in ([], ["--retomou-6-meses", "sim", "--meses-considerados-anterior", "30",
                        "--anos-considerados-anterior", "10"]):
        rc, so, se = _cli(["--idade", "55", "--dias-trabalho-24m", "730",
                           "--meses-com-registo", "120", "--remuneracao-total-12m", "24000",
                           "--beneficio-anterior", "sim", "--meses-apos-anterior", "24",
                           "--anos-apos-anterior", "10", "--json"] + retoma)
        dias_hist = _json(so).get("duracao", {}).get("dias_total")
        if rc != 0 or dias_hist != 660:
            cli_falhas.append("historico sem --anos-carreira-20: %r dias, esperados 660 "
                              "(540 + 2 quinquenios x 60); rc=%r" % (dias_hist, rc))
        # ...e com o n.o 4 aplicado so aos meses, a saida diz que pode ser mais.
        nota = "aplicado so aos MESES: o acrescimo real pode ser MAIOR" in so
        if nota != bool(retoma):
            cli_falhas.append("nota do art. 37.o n.o 4 errada com retoma=%s" % bool(retoma))

    rc, so, se = _cli(cli_base[:6] + ["--remuneracao-total-12m", "nan"])
    if rc != 2 or so:
        cli_falhas.append("R = nan pela linha de comandos: rc=%r" % (rc,))

    rc, so, se = _cli(cli_base + ["--data-desemprego", "2025-06-30"])
    if rc != 0 or "CONSTANTES DE OUTRO ANO" not in so:
        cli_falhas.append("--data-desemprego de outro ano nao avisa: rc=%r" % (rc,))
    # Sem data declarada conta o dia de hoje: na viragem do ano o aviso tem de aparecer.
    for ano_hoje, avisa in ((ano, False), (ano + 1, True)):
        out = desemprego.analisar(ok_caso, const, hoje=_dt.date(ano_hoje, 1, 1))
        if any("CONSTANTES DE OUTRO ANO" in a for a in out["avisos"]) != avisa:
            cli_falhas.append("aviso de constantes velhas errado em %d" % ano_hoje)
    # A ajuda tambem diz lei. Compara-se sem espacos: o argparse parte as linhas consoante a
    # largura do terminal.
    rc, so, se = _cli(["--help"])
    ajuda = "".join(so.split())
    for frase in (
            "o dia SEGUINTE ao da cessacao do contrato (art. 21.o n.o 1). Um contrato que "
            "termina a 2026-12-30 da desemprego a 2026-12-31",
            "Para ex-pensionistas de invalidez a data e outra (n.o 2)",
            "a partir de 2026-12-31, para dizer que o subsidio social de desemprego foi "
            "revogado (Decreto-Lei n.o 166/2026)",
            "NAO inclua os dias que ja contaram para o prazo de garantia de uma prestacao de "
            "desemprego anterior (art. 23.o n.o 2): o motor nao os retira"):
        if rc != 0 or "".join(frase.split()) not in ajuda:
            cli_falhas.append("a ajuda nao diz %r: rc=%r" % (frase, rc))
    if re.search(r"vigor|vigente", ajuda):
        cli_falhas.append("a ajuda diz que alguma coisa ainda esta em vigor")
    check("linha-de-comandos-falha-fechado", not cli_falhas, "; ".join(cli_falhas))

    # (g) A tabela do art. 37.o tem de cobrir TODA a grelha idade x meses. Um buraco
    #     faria o motor levantar excepcao a um utilizador real.
    buracos = []
    for idade in range(16, 71):
        for meses in range(0, 60):
            try:
                desemprego.periodo_concessao(idade, meses, 0)
            except ValueError:
                buracos.append((idade, meses))
    check("tabela-37-cobre-toda-a-grelha", not buracos, "buracos: %s" % buracos[:8])

    # ---- 6. honestidade do repositorio -------------------------------------
    pontos = " ".join(oracle.BLIND_SPOTS)
    pontos_maus = ["falta %r" % s for s in (
        "nao contam para um novo prazo de garantia (art. 23.o n.o 2). O motor NAO retira",
        "As condicoes gerais da PSU estao no art. 8.o do DL n.o 166/2026",
        "o motor NAO as verifica",
        "a PSU tem condicao de recursos (art. 8.o n.o 1)") if s not in pontos]
    pontos_maus += ["ainda diz %r" % s for s in (
        "nao diz se os dias ja tidos em conta", "esse art. 23.o nao esta capturado",
        "nao enuncia essa condicao", "cita o art. 27.o em vez do art. 8.o") if s in pontos]
    check("pontos-cegos-declarados", len(oracle.BLIND_SPOTS) >= 6 and not pontos_maus,
          "%d declarados; %s" % (len(oracle.BLIND_SPOTS), "; ".join(pontos_maus)))
    check("ponto-cego-do-tecto-liquido-declarado",
          any("29" in b and "IRS" in b and "n.o 2 tambem limita o piso" in b
              for b in oracle.BLIND_SPOTS),
          "o maior limite do motor tem de estar na lista, nao so no docstring")

    # `"28" in skill` passava com qualquer preco que contivesse 28. Um check assim
    # e quase tautologico: nao verifica que o artigo esta EXPLICADO, so que dois
    # digitos aparecem algures. Passa a exigir a citacao na forma em que a lei e
    # citada, e a explicacao do tecto que o motor nao consegue calcular.
    skill = _ler("SKILL.md")
    for art in ("22.º", "28.º", "29.º", "37.º"):
        check("skill-cita-art-%s" % art.replace(".º", ""),
              ("art. %s" % art) in skill, "citacao na forma 'art. %s'" % art)
    check("skill-explica-o-tecto-que-nao-calcula",
          "IRS" in skill and "limite superior" in skill.lower(),
          "o maior limite do motor tem de estar explicado, nao so mencionado")

    promessa_doc = re.compile(
        r"(presta\w*|oferec\w*|damos|garant\w*)[^.\n]{0,40}aconselhamento|"
        r"(?<!n[aã]o )substitui[^.\n]{0,20}(advogad|contabilist|seguran[cç]a social)", re.I)
    achados = []
    for f in ("SKILL.md", "README.md", "README.pt.md", "AVISO-FORMAL.md", "DISCLAIMER.md"):
        for m in promessa_doc.finditer(_ler(f)):
            achados.append("%s: %r" % (f, m.group(0)[:60]))
    check("nenhum-documento-promete-aconselhamento", not achados, "; ".join(achados))

    # Os documentos tem de dizer o que o motor faz: frases que contradizem a saida
    # nao podem voltar, e as condicoes que ela enuncia tem de la estar.
    # Nota: o motor NAO escolhe sempre "menos euros" (nao aplica o n.o 2 do art. 29.o
    # ao piso do n.o 5) - so na duracao escolhe a leitura mais curta.
    proibidas = ["nunca maior", "never higher", "e nunca mais**", "and never more**",
                 "the **lowest** amount", "o valor **mais baixo**",
                 "menos euros", "fewer euros", "**menos** (euros ou dias)",
                 "declarar sem os números **rebenta**",
                 "always label the duration one too", "e a duração também**",
                 "se preferir, arredonde", "não diz expressamente se o n.º 2",
                 "porque o art. 27.º não enuncia", "because art. 27.º does not state",
                 "que ele manda aplicar, não está capturado", "which it applies, is not captured",
                 "condição de recursos (art. 27.º", "means-tested household benefit (art. 27.º",
                 "cita o art. 27.º em vez do art. 8.º", "cites art. 27.º instead of art. 8.º",
                 "a saída só fala do pedido pendente"]
    inscrito = "inscrito no serviço público de emprego"
    artigos_220 = "arts. 8.º, 9.º, 21.º, 22.º, 23.º, 24.º, 28.º,"
    artigos_166 = "arts. 8.º, 27.º, 49.º, 61.º, 62.º"
    dia_seguinte = ("um contrato que termina a 2026-12-30 dá desemprego a 2026-12-31 "
                    "(art. 21.º n.º 1)")
    exigidas = {
        ("SKILL.md",): ["28.º-A", inscrito, "art. 9.º n.º 7", "`sd-23`", "art. 37.º n.º 5",
                        artigos_220, artigos_166, dia_seguinte,
                        "condições gerais do art. 8.º do mesmo decreto-lei",
                        "(menos de 360 dias ou a recusa `condicao_de_recursos`), a saída di-lo, "
                        "com data anterior ou sem data",
                        "**não** contam para um novo prazo de garantia (art. 23.º n.º 2)"],
        ("README.md",): ["28.º-A", "registered with the public employment service",
                         "art. 9.º n.º 7", "art. 8.º n.º 2", "art. 37.º n.º 5",
                         artigos_220, artigos_166,
                         "a contract ending 2026-12-30 means unemployment on 2026-12-31 "
                         "(art. 21.º n.º 1)",
                         "general conditions of art. 8.º of the same decree-law",
                         "*majoração por desemprego* (art. 27.º do decreto-lei n.º 166/2026)",
                         "a means-tested household benefit (art. 8.º n.º 1 of the same "
                         "decree-law)",
                         "do **not** count days that already met the qualifying period of an "
                         "earlier unemployment benefit (art. 23.º n.º 2)"],
        ("README.pt.md",): ["28.º-A", inscrito, "art. 9.º n.º 7", "art. 8.º n.º 2",
                            "art. 37.º n.º 5", artigos_220, artigos_166, dia_seguinte,
                            "condições gerais do art. 8.º do mesmo decreto-lei",
                            "majoração por desemprego (art. 27.º do decreto-lei n.º 166/2026)",
                            "sujeita a condição de recursos (art. 8.º n.º 1 do mesmo "
                            "decreto-lei)",
                            "**não** conte os dias que já preencheram o prazo de garantia de "
                            "uma prestação anterior (art. 23.º n.º 2)"],
        ("AVISO-FORMAL.md",): ["28.º-A", inscrito,
                               "registered with the public employment service",
                               "as condições gerais da psu estão no art. 8.º",
                               "o programa **não as verifica**",
                               "the psu's general conditions are in art. 8.º",
                               "the program does **not check them**",
                               "a psu tem condição de recursos (art. 8.º n.º 1)",
                               "the psu is means-tested (art. 8.º n.º 1)",
                               "o programa **não retira** esses dias",
                               "the program does **not remove** those days"],
        ("DISCLAIMER.md",): ["28.º-A"],
        ("assets", "law", "dl-220-2006.md"): [],
        ("docs", "images", "limite-superior.svg"): ["28.º-A"],
        (".github", "ISSUE_TEMPLATE", "valor-diferente.yml"): [],
    }
    doc_erros = []
    for caminho, frases in sorted(exigidas.items()):
        texto = " ".join(_ler(*caminho).split()).lower()
        doc_erros += ["%s ainda diz %r" % (caminho[-1], p) for p in proibidas if p in texto]
        doc_erros += ["%s nao diz %r" % (caminho[-1], p)
                      for p in frases if p.lower() not in texto]
    # As condicoes do art. 27.o nao sao todas as da PSU: o comentario que o dizia nao volta.
    if re.search(r"sem mais\W+nem\W+menos", _ler("scripts", "desemprego.py")):
        doc_erros.append("desemprego.py ainda diz que o art. 27.o tem todas as condicoes")
    check("documentos-dizem-o-que-o-motor-faz", not doc_erros, "; ".join(doc_erros))

    # A contagem de verificacoes, em todos os sitios que a dizem.
    total = len(RESULTS) + 1
    contagens = []
    for rotulo, padrao, texto, todas in (
            ("SKILL.md", r"(\d+)\s+verifica", skill, False),
            ("README.md", r"(\d+) checks", _ler("README.md"), True),
            ("README.md (badge)", r"badge/checks-(\d+)-", _ler("README.md"), True),
            ("README.pt.md", r"(\d+) verifica", _ler("README.pt.md"), True),
            ("README.pt.md (badge)", r"B5es-(\d+)-", _ler("README.pt.md"), True),
            ("banner escuro", r"(\d+) verifica",
             _ler("docs", "images", "aoquetenhodireito-wide-dark-1k.svg"), True),
            ("banner claro", r"(\d+) verifica",
             _ler("docs", "images", "aoquetenhodireito-wide-light-1k.svg"), True),
            ("gates.yml", r"Full gate \((\d+) checks\)",
             _ler(".github", "workflows", "gates.yml"), True)):
        achados = re.findall(padrao, texto)
        if not todas:
            achados = achados[:1]
        if not achados or any(int(n) != total for n in achados):
            contagens.append("%s diz %s" % (rotulo, achados or "nada"))
    check("skill-conta-os-checks-corretamente", not contagens,
          "o sweep tem %d; %s" % (total, "; ".join(contagens)))
    return RESULTS


def _imprimir(res, verboso):
    for nome, ok, det in res:
        if ok and not verboso:
            continue
        print("%-4s %s" % ("PASS" if ok else "FAIL", nome))
        if not ok and det:
            print("       %s" % str(det)[:400])
    falhou = sum(1 for _, ok, _ in res if not ok)
    print()
    print("%d/%d verificacoes passaram" % (len(res) - falhou, len(res)))
    return falhou


def self_test():
    print("--- estado normal ---")
    base = correr()
    if any(not ok for _, ok, _ in base):
        print("SELF-TEST ABORTADO: o gate ja esta vermelho")
        return 1
    print("%d/%d verde" % (len(base), len(base)))

    print("--- com a taxa do art. 28.o corrompida (65 %% -> 70 %%) ---")
    orig = desemprego.montante_mensal

    def patched(R, c, rmmg=None):
        out = orig(R, c, rmmg)
        out["montante_mensal"] = round(out["montante_mensal"] / 0.65 * 0.70, 2)
        return out
    desemprego.montante_mensal = patched
    try:
        falhas = [n for n, ok, _ in correr() if not ok]
    finally:
        desemprego.montante_mensal = orig
    if not falhas:
        print("SELF-TEST FALHOU: o gate ficou verde com a taxa errada")
        return 1
    print("o gate detectou: %s" % ", ".join(falhas[:6]))

    print("--- com as constantes do ano passado ---")
    falhas2 = [n for n, ok, _ in correr(hoje=_dt.date(2099, 1, 1)) if not ok]
    if "constantes-do-ano-corrente" not in falhas2:
        print("SELF-TEST FALHOU: as constantes velhas nao acenderam o alarme")
        return 1
    print("o gate detectou a passagem do ano")

    # Actualizar o IAS e a RMMG tem de ser uma mudanca de UM ficheiro: com outros valores
    # em assets/constantes.json, coerentes entre si e do ano seguinte, todo o gate fica
    # verde. Os valores sao o DOBRO dos actuais: ficticios de proposito, para ninguem os
    # tomar pelos do ano que vem.
    print("--- com constantes novas (ficticias) no ficheiro vivo ---")
    orig_const = desemprego.carregar_constantes

    def constantes_novas(*a, **k):
        c = orig_const(*a, **k)
        c["_meta"]["ano_vigente"] += 1
        for chave in ("IAS", "RMMG"):
            c[chave]["valor"] = round(2 * c[chave]["valor"], 2)
            c[chave]["ano"] = c["_meta"]["ano_vigente"]
        ias, rmmg = c["IAS"]["valor"], c["RMMG"]["valor"]
        c["derivados"].update({
            "tecto_mensal_2_5_IAS": round(2.5 * ias, 2),
            "piso_mensal_1_IAS": ias,
            "piso_majorado_1_15_IAS": round(1.15 * ias, 2),
            "limiar_condicao_recursos_80pc_IAS": round(0.8 * ias, 2),
            "majoracao_diaria_por_filho": round(0.10 * rmmg / 30.0, 2)})
        return c
    ano_novo = constantes_novas()["_meta"]["ano_vigente"]
    desemprego.carregar_constantes = constantes_novas
    try:
        falhas3 = [n for n, ok, _ in correr(hoje=_dt.date(ano_novo, 1, 1)) if not ok]
        falhas4 = [n for n, ok, _ in correr(hoje=_dt.date(ano_novo + 1, 1, 1)) if not ok]
    finally:
        desemprego.carregar_constantes = orig_const
    if falhas3:
        print("SELF-TEST FALHOU: mudar so o ficheiro de constantes acende: %s"
              % ", ".join(falhas3))
        return 1
    if falhas4 != ["constantes-do-ano-corrente"]:
        print("SELF-TEST FALHOU: um ano depois devia acender so o alarme do ano: %s"
              % ", ".join(falhas4))
        return 1
    print("mudar o ficheiro de constantes chega, e o alarme do ano continua ligado")

    # O gate so pode depender do relogio no alarme das constantes. Com o relogio do MOTOR
    # proibido, um check que corra um caso sem passar `hoje` rebenta aqui, e nao no dia em
    # que a resposta mudar.
    print("--- com o relogio proibido ao motor ---")

    class _SemRelogio(_dt.date):
        @classmethod
        def today(cls):
            raise RuntimeError("um check correu um caso sem passar `hoje`")

    class _DatetimeSemRelogio:
        date = _SemRelogio
    orig_dt = desemprego._dt
    desemprego._dt = _DatetimeSemRelogio
    try:
        falhas5 = [n for n, ok, _ in correr() if not ok]
    except RuntimeError as x:
        falhas5 = [str(x)]
    finally:
        desemprego._dt = orig_dt
    if falhas5:
        print("SELF-TEST FALHOU: o gate depende do dia em que corre: %s" % ", ".join(falhas5))
        return 1
    print("nenhum caso depende do dia em que o gate corre")

    print("--- restaurado ---")
    if any(not ok for _, ok, _ in correr()):
        print("SELF-TEST FALHOU: nao restaurou")
        return 1
    print("verde de novo")
    print()
    print("SELF-TEST OK - o gate sabe falhar e sabe voltar a passar")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Gate do aoquetenhodireito")
    p.add_argument("-v", "--verboso", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args(argv)
    if args.self_test:
        return self_test()
    return 1 if _imprimir(correr(), args.verboso) else 0


if __name__ == "__main__":
    sys.exit(main())
