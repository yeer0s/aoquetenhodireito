#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""aoquetenhodireito - subsidio de desemprego (Portugal), calculado offline.

O QUE FAZ
    A partir dos factos que o utilizador indica, devolve: se cumpre o prazo de
    garantia, quanto pode receber por mes, durante quantos dias, e que artigo
    fundamenta cada numero.

O TECTO QUE ESTE MOTOR NAO CONSEGUE CALCULAR
    O art. 29.o n.o 2 limita o subsidio a 75 % do valor LIQUIDO da remuneracao de
    referencia - limite que so cede perante o minimo de 1 x IAS da parte final do
    n.o 1 - e o n.o 3 proibe, EM QUALQUER CASO, que o subsidio exceda esse valor
    liquido. O n.o 4 define liquido como o iliquido menos a taxa contributiva E A
    TAXA DE RETENCAO DO IRS.

    A retencao de IRS depende do escalao, do estado civil, do numero de
    dependentes e da regiao. Um programa offline que nao pergunta a situacao
    fiscal NAO PODE aplicar estes tectos sem inventar um numero. Aplica so o n.o 3
    sobre o ILIQUIDO (R/12), que nunca e inferior ao liquido.

    Por isso o valor devolvido e um LIMITE SUPERIOR do que os arts. 28.o e 29.o
    dao com os factos declarados. Pode ser MAIOR em dois casos, ambos ditos na
    saida: a majoracao de 10 % do art. 28.o-A (nao calculada) e o piso de
    1,15 x IAS do art. 29.o n.o 5, se a RMMG ficou sem resposta.

DIRECCAO DO ERRO - e o inverso do projecto irmao
    No `porreceber` o erro perigoso e dizer que uma divida esta morta. Aqui e
    SOBRESTIMAR um apoio: quem conta com 900 EUR e recebe 700 EUR ja assinou a
    renda. Na DURACAO, onde o texto da lei deixa uma leitura em aberto, este motor
    escolhe a que da menos dias e di-lo. O MONTANTE e um limite superior.

Sem dependencias. Sem rede. stdlib apenas.
"""

import argparse
import datetime as _dt
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
ALGORITHM_VERSION = "1.2.0"

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def carregar_constantes(caminho=None):
    caminho = caminho or os.path.join(_ROOT, "assets", "constantes.json")
    with open(caminho, encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------- tabela do 37.o
#
# Transcrita do art. 37.o n.o 1. Os escaloes de idade sao [min, max) e os de
# meses sao [min, max). A tabela e dados, nao codigo, para que uma alteracao
# legislativa se veja num diff em vez de se esconder num if.

TABELA_37 = [
    # (idade_min, idade_max, meses_min, meses_max, dias, alinea)
    (0,  30, 0,  15,   150, "a) i)"),
    (0,  30, 15, 24,   210, "a) ii)"),
    (0,  30, 24, None, 330, "a) iii)"),
    (30, 40, 0,  15,   180, "b) i)"),
    (30, 40, 15, 24,   330, "b) ii)"),
    (30, 40, 24, None, 420, "b) iii)"),
    (40, 50, 0,  15,   210, "c) i)"),
    (40, 50, 15, 24,   360, "c) ii)"),
    (40, 50, 24, None, 540, "c) iii)"),
    (50, None, 0,  15, 270, "d) i)"),
    (50, None, 15, 24, 480, "d) ii)"),
    (50, None, 24, None, 540, "d) iii)"),
]

# Art. 37.o n.o 2: acrescimo por cada CINCO anos completos com registo de
# remuneracoes nos ultimos 20 anos.
MAJORACAO_37_2 = [(0, 40, 30, "a)"), (40, 50, 45, "b)"), (50, None, 60, "c)")]


def _na_faixa(v, lo, hi):
    return v >= lo and (hi is None or v < hi)


def periodo_concessao(idade, meses_registo, anos_carreira_20=0):
    """Art. 37.o n.os 1 e 2. Devolve (dias_base, acrescimo, alinea, quinquenios)."""
    base = alinea = None
    for imin, imax, mmin, mmax, dias, al in TABELA_37:
        if _na_faixa(idade, imin, imax) and _na_faixa(meses_registo, mmin, mmax):
            base, alinea = dias, al
            break
    if base is None:
        raise ValueError("idade %r / meses %r nao caem em nenhuma alinea do art. 37.o n.o 1"
                         % (idade, meses_registo))
    passo = alm = None
    for imin, imax, dias, al in MAJORACAO_37_2:
        if _na_faixa(idade, imin, imax):
            passo, alm = dias, al
            break
    # Art. 37.o n.o 2: "por cada cinco anos com registo de remuneracoes NOS ULTIMOS
    # 20 ANOS". Duas restricoes, nao uma:
    #   - quinquenios COMPLETOS: 9 anos dao um, nao 1,8;
    #   - a janela e de 20 anos, logo o MAXIMO e 4 quinquenios.
    # Sem o tecto, uma carreira de 30 anos rendia 6 quinquenios e o motor prometia
    # 900 dias onde a lei da 780 - quatro meses de rendimento que nao existem, e
    # logo ao utilizador tipico da faixa dos 50+, que responde "30" a pergunta
    # "quantos anos de carreira". O oraculo tinha a mesma omissao e confirmava o
    # erro: a falha correlacionada que o docstring do oracle.py declara como limite.
    anos_relevantes = min(int(anos_carreira_20), 20)
    quinquenios = anos_relevantes // 5
    return base, passo * quinquenios, alinea, quinquenios, alm


# ------------------------------------------------- art. 37.o n.os 3 e 4
#
# N.o 3: "Para efeitos do disposto nos numeros anteriores sao considerados os
# periodos de registo de remuneracoes posteriores ao termo da concessao das
# prestacoes devidas pela ultima situacao de desemprego, sem prejuizo do disposto
# no numero seguinte."
#   -> quem ja recebeu prestacoes de desemprego so conta, para os n.os 1 (meses)
#      e 2 (anos), o registo POSTERIOR ao termo dessa concessao.
#
# N.o 4: quem retomou actividade "no decurso dos primeiros seis meses de
# atribuicao" ve ainda considerado, na prestacao imediatamente subsequente, "o
# periodo de remuneracoes tido em conta na atribuicao da prestacao ... anterior".
#   -> soma-se o periodo que a prestacao anterior considerou.
#
# O que o texto NAO diz, e por isso se le pela via mais curta:
#   - se o periodo do n.o 4 fica sujeito a janela de 20 anos do n.o 2, e como se
#     cruza com o total que o utilizador declara. O motor nunca conta MAIS do que
#     o total declarado (meses_com_registo / anos_carreira_ultimos_20);
#   - o n.o 5 (acrescimos nao gozados por retoma antes de esgotar o periodo) nao
#     diz como se convertem dias nao gozados em periodos de registo. NAO e
#     modelado. So pode ALONGAR - o erro fica do lado seguro, e e declarado.
#
# Ausencia do facto = o calculo de sempre (contagem bruta), com o aviso de que o
# n.o 3 pode encurtar. Nunca mais generoso do que antes desta regra existir.

CHAVES_HISTORICO = ("beneficio_anterior", "meses_com_registo_apos_anterior",
                    "anos_carreira_apos_anterior", "retomou_nos_primeiros_6_meses",
                    "meses_considerados_no_anterior", "anos_considerados_no_anterior")


def _tri(caso, chave):
    v = caso.get(chave)
    if v is not None and not isinstance(v, bool):
        raise ValueError("%s tem de ser true, false ou ausente (recebido %r)" % (chave, v))
    return v


def _inteiro(caso, chave, minimo=0):
    """Inteiro >= minimo, ou None se ausente. Nunca trunca (25.7 nao e 25) e recusa
    bool, texto, NaN e infinito."""
    v = caso.get(chave)
    if v is None:
        return None
    if (isinstance(v, bool) or not isinstance(v, (int, float))
            or not abs(v) < float("inf") or int(v) != v or v < minimo):
        raise ValueError("%s tem de ser um numero inteiro >= %d (recebido %r)"
                         % (chave, minimo, v))
    return int(v)


def _exigir(caso, chave):
    if caso.get(chave) is None:
        raise ValueError("falta %s: sem esse numero o motor nao calcula" % chave)
    return caso[chave]


def _remuneracao(v):
    """R do art. 28.o n.o 4: um numero finito e nao negativo. O zero so e recusado onde
    R e usado (montante_mensal): uma recusa ou menos de 360 dias nao dependem de R."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not (0 <= v < float("inf")):
        raise ValueError("remuneracao_total_12m tem de ser um numero finito e nao "
                         "negativo (recebido %r)" % (v,))
    return float(v)


def contagem_37_3_4(meses_registo, anos_carreira_20, caso):
    """Art. 37.o n.os 3 e 4. Devolve o dict com os meses e anos a levar aos n.os 1 e 2.

    Falha fechado: declarar um beneficio anterior sem dizer quanto registo houve
    depois dele rebenta, em vez de cair em silencio na contagem bruta - que e
    exactamente a contagem que o n.o 3 proibe.
    """
    ant = _tri(caso, "beneficio_anterior")
    retomou = _tri(caso, "retomou_nos_primeiros_6_meses")
    m_apos = _inteiro(caso, "meses_com_registo_apos_anterior")
    a_apos = _inteiro(caso, "anos_carreira_apos_anterior")
    m_ant = _inteiro(caso, "meses_considerados_no_anterior")
    a_ant = _inteiro(caso, "anos_considerados_no_anterior")
    passos, avisos = [], []

    if ant is not True:
        soltos = [k for k, v in (("meses_com_registo_apos_anterior", m_apos),
                                 ("anos_carreira_apos_anterior", a_apos),
                                 ("retomou_nos_primeiros_6_meses", retomou),
                                 ("meses_considerados_no_anterior", m_ant),
                                 ("anos_considerados_no_anterior", a_ant)) if v is not None]
        if soltos:
            raise ValueError("%s so faz sentido com beneficio_anterior=true (art. 37.o "
                             "n.os 3-4); recebido beneficio_anterior=%r"
                             % (", ".join(soltos), ant))
        return {"meses": meses_registo, "anos": anos_carreira_20 or 0,
                "regra": "desconhecido" if ant is None else "sem_anterior",
                "passos": passos, "avisos": avisos}

    if m_apos is None or a_apos is None:
        raise ValueError("beneficio_anterior=true exige meses_com_registo_apos_anterior e "
                         "anos_carreira_apos_anterior: o art. 37.o n.o 3 so conta o registo "
                         "POSTERIOR ao termo da concessao anterior, e sem esses numeros o "
                         "motor teria de usar a contagem bruta, que sobrestima a duracao.")

    meses_ef, anos_ef, regra = m_apos, a_apos, "n3"
    passos.append("Art. 37.o n.o 3: so contam os periodos de registo posteriores ao termo "
                  "da concessao anterior -> %d meses, %d anos." % (m_apos, a_apos))

    if retomou is True and m_ant is not None and a_ant is not None:
        meses_ef, anos_ef, regra = m_apos + m_ant, a_apos + a_ant, "n3+n4"
        passos.append("Art. 37.o n.o 4: retomou actividade nos primeiros seis meses da "
                      "prestacao anterior -> soma-se o periodo que ela considerou: "
                      "%d + %d = %d meses, %d + %d = %d anos."
                      % (m_apos, m_ant, meses_ef, a_apos, a_ant, anos_ef))
    elif retomou is True:
        avisos.append("Art. 37.o n.o 4 NAO aplicado: declarou que retomou actividade nos "
                      "primeiros seis meses da prestacao anterior, mas nao indicou os meses "
                      "e anos que essa prestacao considerou. O motor usa so o n.o 3 - a "
                      "leitura mais curta. A duracao real pode ser MAIOR.")
    elif retomou is None:
        avisos.append("Se retomou actividade nos primeiros seis meses da prestacao anterior, "
                      "o art. 37.o n.o 4 manda considerar tambem o periodo de remuneracoes "
                      "que ela teve em conta. Nao foi declarado: o motor usa so o n.o 3.")

    if meses_ef > meses_registo:
        passos.append("Nunca mais do que o total declarado: %d meses -> %d."
                      % (meses_ef, meses_registo))
        meses_ef = meses_registo
    if anos_carreira_20 is None:
        # Total nao declarado: e pelo menos a parte declarada, logo contam os anos do
        # n.o 3. A soma do n.o 4 precisa do total que a limita - sem ele nao e feita.
        anos_ef = a_apos
        avisos.append("Nao declarou o total de anos com registo nos ultimos 20 "
                      "(--anos-carreira-20): para o acrescimo contam so os %d anos "
                      "posteriores ao termo da concessao anterior (art. 37.o n.o 3).%s"
                      % (a_apos, " O n.o 4 foi aplicado so aos MESES: o acrescimo real "
                                 "pode ser MAIOR." if regra == "n3+n4" else ""))
    elif anos_ef > anos_carreira_20:
        passos.append("Nunca mais do que o total declarado nos ultimos 20 anos: %d anos -> %d. "
                      "O texto do n.o 4 nao diz se a janela de 20 anos do n.o 2 se lhe aplica; "
                      "o motor le-o pela via mais curta." % (anos_ef, anos_carreira_20))
        anos_ef = anos_carreira_20

    avisos.append("Art. 37.o n.o 5 NAO modelado: se retomou trabalho antes de esgotar a "
                  "prestacao anterior e nao chegou a gozar os acrescimos do n.o 2, os periodos "
                  "que nao foram considerados relevam agora para o acrescimo. O texto nao diz "
                  "como se convertem, pelo que o acrescimo real pode ser MAIOR do que o "
                  "mostrado - nunca menor por esta razao.")
    avisos.append("Prazo de garantia com prestacao anterior: pelo art. 23.o n.o 2, os periodos "
                  "de registo de remuneracoes relevantes para o preenchimento de um prazo de "
                  "garantia com atribuicao de prestacoes de desemprego NAO sao considerados "
                  "para o prazo de garantia em nova situacao de desemprego. Este motor NAO "
                  "retira esses dias: conta os que declarou. Se os incluiu nos dias de trabalho "
                  "dos ultimos 24 meses, retire-os e volte a correr - sem eles pode NAO cumprir "
                  "os 360 dias do art. 22.o n.o 1. Confirme na Seguranca Social Direta.")
    return {"meses": meses_ef, "anos": anos_ef, "regra": regra,
            "passos": passos, "avisos": avisos}


def duracao(idade, meses_registo, anos_carreira_20, caso=None):
    """Art. 37.o n.os 1 a 4, encadeados. O que o analisar() e o crosscheck usam."""
    anos = None if anos_carreira_20 is None else int(anos_carreira_20)
    c = contagem_37_3_4(int(meses_registo), anos, caso or {})
    base, acresc, alinea, quinq, alm = periodo_concessao(idade, c["meses"], c["anos"])
    return {"dias_base": base, "acrescimo_dias": acresc, "alinea": alinea,
            "quinquenios_contados": quinq, "alinea_acrescimo": alm,
            "dias_total": base + acresc, "contagem": c}


# ------------------------------------------------------------------- montante

def montante_mensal(remuneracao_total_12m, const, remuneracoes_atingem_rmmg=None):
    """Art. 28.o + art. 29.o n.os 1, 3 (so sobre o ILIQUIDO) e 5. Devolve dict com o
    encadeamento visivel.

    NAO aplica o tecto do n.o 2 do art. 29.o - ver o docstring do modulo.
    """
    remuneracao_total_12m = _remuneracao(remuneracao_total_12m)
    if remuneracao_total_12m == 0:
        raise ValueError("remuneracao_total_12m tem de ser maior do que zero para calcular "
                         "o montante (recebido 0)")
    ias = const["IAS"]["valor"]
    taxa = const["taxa_subsidio"]["percentagem"]

    # Art. 28.o n.o 4: remuneracao de referencia = R/360.
    ref_diaria = remuneracao_total_12m / 360.0
    # Art. 28.o n.o 1: 65 %, na base de 30 dias por mes.
    bruto_diario = ref_diaria * taxa
    bruto_mensal = bruto_diario * 30.0

    passos = [
        "Art. 28.o n.o 4: remuneracao de referencia = %.2f / 360 = %.4f EUR/dia."
        % (remuneracao_total_12m, ref_diaria),
        "Art. 28.o n.o 1: 65 %% de %.4f = %.4f EUR/dia; x30 = %.2f EUR/mes."
        % (ref_diaria, bruto_diario, bruto_mensal),
    ]

    valor = bruto_mensal
    tecto = 2.5 * ias
    piso = ias
    if valor > tecto:
        passos.append("Art. 29.o n.o 1: tecto de 2,5 x IAS = %.2f EUR -> reduzido." % tecto)
        valor = tecto
    elif valor < piso:
        passos.append("Art. 29.o n.o 1: piso de 1 x IAS = %.2f EUR -> elevado." % piso)
        valor = piso

    # Art. 29.o n.o 5: se as remuneracoes de base atingirem a RMMG, o piso sobe a
    # 1,15 IAS. So se aplica quando o utilizador CONFIRMA o pressuposto - inferi-lo
    # da media anual estaria errado, porque a media pode atingir a RMMG sem que as
    # remuneracoes mensais a atinjam.
    piso_maj = 1.15 * ias
    antes_do_n5 = valor
    if remuneracoes_atingem_rmmg and valor < piso_maj:
        passos.append("Art. 29.o n.o 5: remuneracoes atingem a RMMG (%.2f EUR) -> piso "
                      "majorado de 1,15 x IAS = %.2f EUR. O n.o 5 aplica-se sem prejuizo dos "
                      "limites do decreto-lei: o tecto de 75 %% do liquido (n.o 2, que so "
                      "cede perante o minimo de 1 x IAS) e o do n.o 3 tambem limitam este "
                      "piso. O motor nao conhece o liquido e nao calcula o tecto do n.o 2: "
                      "o valor real pode ser menor."
                      % (const["RMMG"]["valor"], piso_maj))
        valor = piso_maj

    # Art. 29.o n.o 3: o subsidio nao excede "em qualquer caso" o valor liquido - vale
    # tambem contra os pisos do n.o 1 e do n.o 5, e por isso vem DEPOIS deles. O motor
    # so conhece o iliquido, que nunca e inferior ao liquido: e um tecto seguro.
    # O n.o 2 tambem limita o piso do n.o 5 ("sem prejuizo dos limites..."), mas incide
    # sobre o liquido, que o motor nao conhece: nao e calculado, e a saida di-lo.
    # NAO trocar por min(valor, 0,75 x R/12): o n.o 2 cede perante o minimo de 1 x IAS.
    tecto_iliquido = ref_diaria * 30.0
    if valor > tecto_iliquido:
        passos.append("Art. 29.o n.o 3: o subsidio nao pode, em qualquer caso, exceder o "
                      "valor LIQUIDO da remuneracao de referencia. O motor so conhece o "
                      "ILIQUIDO, %.2f EUR/mes -> reduzido a esse valor. O tecto real, "
                      "sobre o liquido, e MAIS BAIXO." % tecto_iliquido)
        valor = tecto_iliquido

    # RMMG sem resposta: diz-se para quanto o n.o 5 elevaria o valor (ja depois do
    # tecto do n.o 3), e so quando o pode mesmo elevar.
    se_atingir_rmmg = None
    if remuneracoes_atingem_rmmg is None:
        alternativa = round(min(max(antes_do_n5, piso_maj), tecto_iliquido), 2)
        if alternativa > round(valor, 2):
            se_atingir_rmmg = alternativa
            passos.append("Art. 29.o n.o 5 NAO aplicado: nao foi confirmado se as "
                          "remuneracoes atingem a RMMG (%.2f EUR). Se atingirem, o valor "
                          "sobe ate %.2f EUR (--atinge-rmmg)."
                          % (const["RMMG"]["valor"], alternativa))

    return {"remuneracao_referencia_diaria": round(ref_diaria, 4),
            "bruto_mensal_antes_de_limites": round(bruto_mensal, 2),
            "montante_mensal": round(valor, 2),
            "montante_se_atingir_rmmg": se_atingir_rmmg,
            "tecto_2_5_ias": round(tecto, 2),
            "piso_1_ias": round(piso, 2),
            "piso_majorado_1_15_ias": round(piso_maj, 2),
            "tecto_iliquido_art_29_3": round(tecto_iliquido, 2),
            "passos": passos}


# --------------------------------------------------------------------- recusas

# Ditos na recusa `condicao_de_recursos` e a quem tem menos de 360 dias, com desemprego
# anterior a 31-12-2026 (ou sem data, corrido antes desse dia). O motor nao os decide.
PONTOS_EM_ABERTO = (
    "Ha dois pontos que a lei deixa em aberto e este motor nao decide: se o art. 61.o n.o 2 "
    "do Decreto-Lei n.o 166/2026, que garante aos 'titulares' do subsidio social a "
    "continuidade ate ao termo do periodo de concessao, abrange um pedido ainda pendente, "
    "ou apresentado, depois de 31-12-2026; e que prestacao se segue a um subsidio de "
    "desemprego que se esgote depois dessa data. Pergunte a Seguranca Social. ")

# A condicao de recursos da PSU esta no art. 8.o n.o 1 (als. b) a d)); o art. 27.o e so o
# da majoracao.
SUCESSOR_DO_SOCIAL = (
    "O sucessor e a majoracao por desemprego (art. 27.o do Decreto-Lei n.o 166/2026) da "
    "prestacao social unica (PSU), prestacao do agregado com condicao de recursos (art. 8.o "
    "n.o 1 do Decreto-Lei n.o 166/2026)")

RECUSAS = [
    ("trabalhador_independente",
     "E trabalhador independente / por conta propria (recibos verdes).",
     "Este diploma cobre expressamente 'trabalhadores por conta de outrem' (titulo do "
     "DL 220/2006 e art. 8.o n.o 1). Os independentes tem regime proprio, nao capturado "
     "aqui. Os valores seriam outros.",
     "8.o n.o 1"),

    ("nao_reside_em_portugal",
     "Nao reside em territorio nacional.",
     "Art. 8.o n.o 1: a titularidade exige residencia em territorio nacional. "
     "Situacoes transfronteiricas regem-se por coordenacao europeia nao modelada aqui.",
     "8.o n.o 1"),

    ("ex_pensionista_invalidez",
     "E ex-pensionista de invalidez declarado apto para o trabalho.",
     "Arts. 8.o n.o 3 e 32.o: regime e montantes proprios, e o art. 36.o n.o 2 muda a "
     "data de inicio. Nao esta modelado.",
     "8.o n.o 3"),

    ("subsidio_parcial",
     "Trabalha a tempo parcial e quer subsidio de desemprego PARCIAL.",
     "Arts. 27.o, 33.o e 39.o: regime autonomo de calculo. Nao esta modelado.",
     "33.o"),

    ("saida_voluntaria_sem_justa_causa",
     "Pediu a demissao sem justa causa, ou nao pediu a renovacao de um contrato "
     "que dela dependia.",
     "Art. 9.o: o desemprego so e involuntario nos casos que o artigo enumera. O n.o 6 "
     "exclui expressamente quem nao solicita a renovacao. Sem desemprego involuntario "
     "nao ha direito ao subsidio. ATENCAO, duas situacoes em que quem sai por "
     "iniciativa propria TEM desemprego involuntario - se for o seu caso, nao marque "
     "este facto: a resolucao com JUSTA CAUSA pelo trabalhador (art. 9.o n.o 1 al. c)); "
     "e a denuncia do contrato pelo trabalhador com o estatuto de vitima de violencia "
     "domestica (art. 9.o n.o 7).",
     "9.o n.o 6"),

    ("despedimento_por_facto_imputavel_sem_accao",
     "Foi despedido por justa causa por facto que lhe e imputavel e NAO intentou "
     "accao judicial contra o empregador.",
     "Art. 9.o n.o 2 al. a): nesse caso a presuncao de desemprego involuntario so opera "
     "se o trabalhador fizer prova da propositura de accao judicial.",
     "9.o n.o 2"),

    ("condicao_de_recursos",
     "Quer saber o SUBSIDIO SOCIAL de desemprego (condicao de recursos).",
     "O art. 24.o n.o 2 fixa o limiar em 80 % do IAS mas remete a capitacao para a "
     "escala de equivalencia da lei da condicao de recursos (DL n.o 70/2010), que NAO "
     "esta capturada neste repositorio. Calcular a capitacao sem essa escala daria um "
     "numero inventado. O limiar por pessoa e indicado abaixo, a titulo indicativo. "
     "ATENCAO: o art. 24.o e revogado pelo Decreto-Lei n.o 166/2026 com efeitos a "
     "31-12-2026 e o subsidio social de desemprego acaba nessa data (quem ja o recebe "
     "mantem-no ate ao fim do periodo). " + PONTOS_EM_ABERTO + SUCESSOR_DO_SOCIAL + ".",
     "24.o n.o 2"),
]

RECUSAS_POR_CHAVE = {r[0]: r for r in RECUSAS}


# ------------------------------------------- fim do subsidio social (DL 166/2026)
#
# O art. 62.o al. j) do DL 166/2026 revoga os n.os 2 a 4 do art. 22.o e os arts. 24.o,
# 30.o, 31.o e 38.o do DL 220/2006; o art. 63.o fixa os efeitos a 31-12-2026 (ver
# assets/law/dl-166-2026.md). Quando ha data do DESEMPREGO declarada e ela que decide, e
# so ela: nada disto depende do ano das constantes nem do dia de hoje. Um caso anterior
# recebe o texto de sempre.
#
# SEM data, o dia da corrida so decide se a pergunta tem de ser feita: ate a vespera o
# texto e o de sempre; desse dia em diante o desemprego pode ser anterior ou nao, e a
# saida pede a data em vez de presumir uma.
FIM_SUBSIDIO_SOCIAL = _dt.date(2026, 12, 31)


def regime_social(data_desemprego, hoje):
    """Devolve "vigente", "revogado" ou "sem_data" (falta a data de que a resposta depende)."""
    if data_desemprego is not None:
        return "revogado" if data_desemprego >= FIM_SUBSIDIO_SOCIAL else "vigente"
    return "sem_data" if hoje >= FIM_SUBSIDIO_SOCIAL else "vigente"


# Art. 61.o n.o 2 do DL 166/2026: protege os "titulares" e nao diz o que acontece a quem
# volta a trabalhar e perde esse emprego ja depois da revogacao. O motor nao decide.
REGRESSO_AO_TRABALHO = (
    "Fica um caso por decidir: quem ja recebia o subsidio social, voltou a trabalhar e "
    "perdeu esse emprego a partir de 31-12-2026. O art. 61.o n.o 2 do Decreto-Lei n.o "
    "166/2026 protege os 'titulares' desse subsidio ate ao termo do periodo de concessao, "
    "e este motor nao sabe se isso abrange esse caso: pergunte a Seguranca Social. ")

SOCIAL_REVOGADO = (
    "O subsidio social de desemprego foi REVOGADO pelo Decreto-Lei n.o 166/2026 "
    "(art. 62.o al. j)), com efeitos a 31-12-2026 (art. 63.o), e a data do desemprego "
    "que declarou nao e anterior a esse dia. " + REGRESSO_AO_TRABALHO)

# DL 166/2026. As condicoes da MAJORACAO sao as do art. 27.o n.os 1 a 4 e 7. Nao sao todas:
# a propria PSU depende ainda das condicoes gerais do art. 8.o (rendimentos e patrimonio,
# entre outras). A saida resume-as e remete para o artigo; o motor nao as verifica.
PSU_DESEMPREGO = (
    "O que a lei preve agora e a MAJORACAO POR DESEMPREGO da prestacao social unica "
    "(PSU), art. 27.o do Decreto-Lei n.o 166/2026. Condicoes proprias da majoracao, que se "
    "juntam as condicoes gerais da PSU indicadas a seguir: o requerente ou titular da "
    "PSU, ou elemento do seu agregado familiar, tem de ser beneficiario do regime geral de "
    "seguranca social e estar em desemprego involuntario, sem direito ao subsidio de "
    "desemprego por nao ter cumprido o prazo de garantia ou por ter esgotado os periodos "
    "de concessao (n.o 1); e, se nao houve atribuicao previa de subsidio de desemprego, "
    "tem de ter cumprido 120 dias de trabalho por conta de outrem, com registo de "
    "remuneracoes, nos 12 meses imediatamente anteriores a data do desemprego (n.o 3). A "
    "majoracao e uma por agregado familiar e corresponde a diferenca entre 80 % do IAS e o "
    "montante global da PSU (n.o 1): nao existe quando esse montante ja e igual ou "
    "superior a 80 % do IAS (n.o 2). So e concedida durante os primeiros seis meses de "
    "atribuicao da PSU (n.o 4). Nao e acumulavel com outras majoracoes previstas no mesmo "
    "decreto-lei, nem com subsidios de identica natureza atribuidos por outro regime de "
    "proteccao social de inscricao obrigatoria, por referencia ao mesmo beneficiario da "
    "majoracao (n.o 7). A propria PSU depende ainda das condicoes gerais do art. 8.o do "
    "mesmo decreto-lei, todas elas exigidas. Entre outras (n.o 1): residir em territorio "
    "nacional (al. a)); os rendimentos do requerente e do agregado familiar serem inferiores "
    "ao valor da PSU (al. b)); o patrimonio mobiliario de ambos nao ser superior a 60 vezes "
    "o IAS (al. c)), nem o valor dos bens moveis sujeitos a registo (al. d)); e, se foi o "
    "requerente a cessar o contrato, por denuncia ou resolucao sem justa causa, ter "
    "decorrido pelo menos um ano ate ao requerimento da PSU, salvo se lhe tiver sido "
    "reconhecido o estatuto de vitima de violencia domestica (al. e)). Leia o art. 8.o "
    "completo: este motor nao verifica nenhuma destas condicoes. "
    "Este motor nao calcula a PSU nem sabe se tem direito a "
    "ela: va a Seguranca Social.")

RECUSA_SOCIAL_REVOGADO = (
    "condicao_de_recursos",
    RECUSAS_POR_CHAVE["condicao_de_recursos"][1],
    SOCIAL_REVOGADO + PSU_DESEMPREGO,
    "62.o al. j) do Decreto-Lei n.o 166/2026")

# Nao diz que o desemprego e posterior ao fim do subsidio social: nao se sabe.
SOCIAL_SEM_DATA = (
    "FALTA A DATA DO DESEMPREGO, e a resposta sobre o subsidio social de desemprego "
    "depende dela: o Decreto-Lei n.o 166/2026 REVOGOU esse subsidio (art. 62.o al. j)), "
    "com efeitos a 31-12-2026 (art. 63.o). Este motor nao presume a data: declare-a "
    "(--data-desemprego AAAA-MM-DD, ou data_desemprego no JSON do caso) para ter a "
    "resposta do seu caso. A data do desemprego e o dia SEGUINTE ao da cessacao do contrato "
    "(art. 21.o n.o 1 do Decreto-Lei n.o 220/2006): um contrato que cessa a 30-12-2026 da "
    "desemprego a 31-12-2026 (para ex-pensionistas de invalidez a data e outra, n.o 2). "
    "A quem ja e titular desse subsidio, o art. 61.o n.o 2 do mesmo "
    "decreto-lei garante a continuidade ate ao termo do periodo de concessao. Para "
    "desemprego anterior a 31-12-2026 ha dois pontos que o texto deixa em aberto e este "
    "motor nao decide: se essa garantia abrange um pedido ainda pendente, ou apresentado, "
    "depois dessa data; e que prestacao se segue a um subsidio de desemprego que se esgote "
    "depois dela. Para desemprego a partir de 31-12-2026 a via e outra. "
    + REGRESSO_AO_TRABALHO)

RECUSA_SOCIAL_SEM_DATA = (
    "condicao_de_recursos",
    RECUSAS_POR_CHAVE["condicao_de_recursos"][1],
    SOCIAL_SEM_DATA + PSU_DESEMPREGO,
    "62.o al. j) do Decreto-Lei n.o 166/2026")

# O que muda na saida fora do regime "vigente": (texto, porta de recusa).
SOCIAL_FORA_DE_VIGOR = {
    "revogado": (SOCIAL_REVOGADO + PSU_DESEMPREGO, RECUSA_SOCIAL_REVOGADO),
    "sem_data": (SOCIAL_SEM_DATA + PSU_DESEMPREGO, RECUSA_SOCIAL_SEM_DATA),
}


# ----------------------------------------------------------------------- motor

# Todas as chaves que o motor le num caso. Uma chave fora desta lista e um erro.
CHAVES_CASO = ("idade", "dias_trabalho_24m", "meses_com_registo",
               "remuneracao_total_12m", "anos_carreira_ultimos_20",
               "remuneracoes_atingem_rmmg", "factos", "data_desemprego") + CHAVES_HISTORICO

# Limite de plausibilidade, NAO uma idade legal de acesso.
IDADE_PLAUSIVEL = (1, 120)


def _validar(caso):
    """Entrada impossivel da erro, nunca um numero. Devolve (factos, data_desemprego).

    Valida o que estiver PRESENTE; o que falta e exigido onde e lido (um caso de
    recusa nao precisa de remuneracoes).
    """
    if not isinstance(caso, dict):
        raise ValueError("o caso tem de ser um objecto JSON {chave: valor} (recebido %s)"
                         % type(caso).__name__)
    estranhas = sorted(str(k) for k in set(caso) - set(CHAVES_CASO))
    if estranhas:
        raise ValueError("chaves desconhecidas no caso: %s. Chaves aceites: %s"
                         % (", ".join(estranhas), ", ".join(CHAVES_CASO)))

    factos = caso.get("factos")
    if factos is None:
        factos = {}
    if not isinstance(factos, dict):
        raise ValueError("factos tem de ser um objecto {facto: true/false} (recebido %r)"
                         % (factos,))
    desconhecidas = sorted(str(k) for k in set(factos) - set(RECUSAS_POR_CHAVE))
    if desconhecidas:
        raise ValueError("factos desconhecidos (nao ha porta de recusa definida): %s"
                         % ", ".join(desconhecidas))
    for chave in sorted(factos):
        if not isinstance(factos[chave], bool):
            raise ValueError("factos.%s tem de ser true ou false (recebido %r)"
                             % (chave, factos[chave]))

    _tri(caso, "remuneracoes_atingem_rmmg")
    if caso.get("remuneracao_total_12m") is not None:
        _remuneracao(caso["remuneracao_total_12m"])
    for chave in ("dias_trabalho_24m", "meses_com_registo", "anos_carreira_ultimos_20"):
        _inteiro(caso, chave)
    idade = _inteiro(caso, "idade", IDADE_PLAUSIVEL[0])
    if idade is not None and idade > IDADE_PLAUSIVEL[1]:
        raise ValueError("idade tem de ser um numero inteiro entre %d e %d (recebido %r)"
                         % (IDADE_PLAUSIVEL[0], IDADE_PLAUSIVEL[1], caso["idade"]))

    data = caso.get("data_desemprego")
    if data is not None:
        try:
            data = _dt.date.fromisoformat(data)
        except (TypeError, ValueError):
            raise ValueError("data_desemprego tem de ser uma data AAAA-MM-DD (recebido %r)"
                             % (caso["data_desemprego"],))
    return factos, data


def analisar(caso, const=None, hoje=None):
    const = const or carregar_constantes()
    recusas, avisos = [], []

    factos, data_desemprego = _validar(caso)

    # As constantes sao de UM ano, e quem usa o programa nao corre o sweep.
    ano_const = const["_meta"]["ano_vigente"]
    hoje = hoje or _dt.date.today()
    outro_ano = None
    if data_desemprego is not None:
        if data_desemprego.year != ano_const:
            outro_ano = "a data do desemprego declarada e %s" % data_desemprego.isoformat()
    elif hoje.year > ano_const:
        outro_ano = "hoje e %d" % hoje.year
    if outro_ano:
        avisos.append("CONSTANTES DE OUTRO ANO: o IAS e a RMMG deste programa sao os de %d "
                      "e %s. Os montantes mostrados podem estar errados - actualize o "
                      "programa ou confirme na Seguranca Social." % (ano_const, outro_ano))

    # None enquanto o subsidio social vigora para este caso.
    social_fora = SOCIAL_FORA_DE_VIGOR.get(regime_social(data_desemprego, hoje))

    for chave in sorted(factos):
        if factos[chave]:
            r = RECUSAS_POR_CHAVE[chave]
            if social_fora and chave == "condicao_de_recursos":
                r = social_fora[1]
            recusas.append({"chave": r[0], "facto": r[1], "porque": r[2], "artigo": r[3]})

    out = {"algorithm_version": ALGORITHM_VERSION,
           "ano_constantes": const["_meta"]["ano_vigente"],
           "IAS": const["IAS"]["valor"],
           "recusas": recusas,
           "avisos": avisos}

    if recusas:
        out["estado"] = "RECUSA"
        out["o_que_isto_significa"] = (
            "O motor RECUSA calcular este caso. Nao e uma falha: e o motor a reconhecer "
            "que os factos indicados caem fora do regime que tem verificado. Cada recusa "
            "cita o artigo que a obriga. Contacte a Seguranca Social (300 502 502) ou o "
            "seu centro de emprego.")
        # O limiar do art. 24.o n.o 2 so e indicativo enquanto o artigo existe.
        if not social_fora and any(r["chave"] == "condicao_de_recursos" for r in recusas):
            out["indicativo_condicao_de_recursos"] = (
                "A titulo meramente indicativo: o art. 24.o n.o 2 fixa o limiar em 80 %% "
                "do IAS, ou seja %.2f EUR por mes de rendimento do agregado - MAS a "
                "capitacao e ponderada por uma escala de equivalencia que este "
                "repositorio nao tem. Nao use este numero como resposta."
                % (0.8 * const["IAS"]["valor"]))
        return _rodape(out)

    # ---- prazo de garantia (art. 22.o n.o 1) --------------------------------
    dias = int(_exigir(caso, "dias_trabalho_24m"))
    cumpre = dias >= 360
    out["prazo_de_garantia"] = {
        "exigido_dias": 360,
        "declarado_dias": dias,
        "cumpre": cumpre,
        "artigo": "22.o n.o 1",
        "nota": "360 dias de trabalho por conta de outrem com registo de remuneracoes "
                "nos 24 meses imediatamente anteriores a data do desemprego.",
    }
    if not cumpre and social_fora:
        out["estado"] = "NAO_CUMPRE_PRAZO_DE_GARANTIA"
        out["o_que_isto_significa"] = (
            "Com %d dias nos ultimos 24 meses NAO cumpre o prazo de garantia de 360 dias "
            "do art. 22.o n.o 1, pelo que nao ha direito ao subsidio de desemprego. "
            "NAO PARE AQUI. ATENCAO: " % dias + social_fora[0])
        return _rodape(out)
    if not cumpre:
        out["estado"] = "NAO_CUMPRE_PRAZO_DE_GARANTIA"
        out["o_que_isto_significa"] = (
            "Com %d dias nos ultimos 24 meses NAO cumpre o prazo de garantia de 360 dias "
            "do art. 22.o n.o 1, pelo que nao ha direito ao subsidio de desemprego. "
            "NAO PARE AQUI: o art. 22.o n.o 2 preve um prazo de garantia de apenas 180 "
            "dias em 12 meses para o SUBSIDIO SOCIAL de desemprego, e o n.o 3 baixa-o "
            "para 120 dias quando o desemprego resulta de caducidade de contrato a termo. "
            "Esses dependem de condicao de recursos (art. 24.o), que este motor nao "
            "calcula. Va a Seguranca Social - pode ter direito a uma prestacao diferente. "
            "ATENCAO: o Decreto-Lei n.o 166/2026 revoga os n.os 2 a 4 do art. 22.o e o "
            "art. 24.o com efeitos a 31-12-2026: o subsidio social de desemprego acaba "
            "nessa data (quem ja o recebe mantem-no ate ao fim do periodo). " % dias
            + PONTOS_EM_ABERTO + SUCESSOR_DO_SOCIAL +
            ": a majoracao completa a PSU do agregado ate 80 % do IAS, so nos primeiros seis "
            "meses da PSU, e exige 120 dias de trabalho por conta de outrem nos 12 meses "
            "anteriores ao desemprego quando nao houve subsidio de desemprego antes.")
        return _rodape(out)

    # ---- montante -----------------------------------------------------------
    m = montante_mensal(_exigir(caso, "remuneracao_total_12m"), const,
                        caso.get("remuneracoes_atingem_rmmg"))
    out["montante"] = m

    # ---- duracao ------------------------------------------------------------
    # anos_carreira_ultimos_20 ausente = nao declarado, e nao zero (contagem_37_3_4).
    d = duracao(int(_exigir(caso, "idade")), _exigir(caso, "meses_com_registo"),
                caso.get("anos_carreira_ultimos_20"), caso)
    c = d["contagem"]
    base, acresc, alinea, quinq, alm = (d["dias_base"], d["acrescimo_dias"], d["alinea"],
                                        d["quinquenios_contados"], d["alinea_acrescimo"])
    avisos.extend(c["avisos"])
    # Sem os anos de carreira falta o acrescimo do n.o 2: nao se diz "0 dias" do que nao
    # foi declarado. Com prestacao anterior contam os anos posteriores, sempre declarados.
    sem_anos = (caso.get("anos_carreira_ultimos_20") is None
                and c["regra"] not in ("n3", "n3+n4"))
    # O n.o 4 manda somar os anos da prestacao anterior e, sem o total dos ultimos 20, nao
    # foram somados: um zero so diz respeito aos anos posteriores, nao e o resultado.
    n4_sem_total = (caso.get("anos_carreira_ultimos_20") is None
                    and c["regra"] == "n3+n4" and acresc == 0)
    nao_calculado = sem_anos or n4_sem_total
    out["duracao"] = {
        "dias_base": base,
        "artigo_base": "37.o n.o 1 al. %s" % alinea,
        # None (null no JSON) = nao calculado; 0 = calculado e igual a zero.
        "acrescimo_dias": None if nao_calculado else acresc,
        "artigo_acrescimo": "37.o n.o 2 al. %s" % alm,
        "quinquenios_contados": None if nao_calculado else quinq,
        "dias_total": base + acresc,
        "meses_aproximados": round((base + acresc) / 30.0, 1),
        "regra_art_37_3": c["regra"],
        "meses_contados": c["meses"],
        "anos_contados": c["anos"],
        "passos": c["passos"],
    }

    if sem_anos:
        frase_acresc = "sem acrescimo: anos de carreira nao declarados; pode ser MAIOR"
    elif n4_sem_total:
        frase_acresc = ("sem acrescimo pelos anos posteriores a prestacao anterior (menos "
                        "de cinco); os anos do n.o 4 nao foram somados porque nao declarou "
                        "o total dos ultimos 20; pode ser MAIOR")
    else:
        frase_acresc = ("mais %d dias de acrescimo pelo n.o 2 (%d quinquenios de carreira)"
                        % (acresc, quinq))

    out["estado"] = "TEM_DIREITO"
    out["o_que_isto_significa"] = (
        "Cumpre o prazo de garantia (%d dias >= 360, art. 22.o n.o 1). Estimativa: ate "
        "%.2f EUR por mes, durante %d dias (%.1f meses) - %d dias de base pelo art. 37.o "
        "n.o 1 al. %s, %s."
        % (dias, m["montante_mensal"], base + acresc, (base + acresc) / 30.0,
           base, alinea, frase_acresc))
    if c["regra"] in ("n3", "n3+n4"):
        out["o_que_isto_significa"] += (
            " Contados so os periodos que o art. 37.o n.o 3%s admite: %d meses, %d anos."
            % (" e o n.o 4" if c["regra"] == "n3+n4" else "", c["meses"], c["anos"]))

    # A frase que nao pode faltar, com as condicoes de que depende.
    pode_subir = ("a majoracao de 10 % do art. 28.o-A, explicada abaixo, que este valor "
                  "NAO inclui")
    if m["montante_se_atingir_rmmg"] is not None:
        pode_subir += (
            "; e o piso do art. 29.o n.o 5, porque NAO foi confirmado se as remuneracoes "
            "atingem a RMMG - se atingirem, eleva este valor ate %.2f EUR (declare-o com "
            "--atinge-rmmg)" % m["montante_se_atingir_rmmg"])
    out["este_valor_e_um_limite_superior"] = (
        "IMPORTANTE - %.2f EUR nao e uma promessa. E o LIMITE SUPERIOR do que os arts. "
        "28.o e 29.o dao com os factos declarados. Pode ser MENOR: o art. 29.o n.o 2 "
        "limita o subsidio a 75 %% do valor LIQUIDO da sua remuneracao de referencia "
        "(limite que so cede perante o minimo de 1 x IAS do n.o 1) e o n.o 3 proibe, em "
        "qualquer caso, que exceda esse valor liquido. O liquido e o iliquido menos a taxa "
        "contributiva E A RETENCAO DE IRS (n.o 4), que depende do escalao, do estado civil, "
        "dos dependentes e da regiao: este programa nao a pergunta e so aplica o n.o 3 "
        "sobre o ILIQUIDO (%.2f EUR/mes). Pode ser MAIOR por: %s. Nao assuma compromissos "
        "financeiros com base neste numero."
        % (m["montante_mensal"], m["tecto_iliquido_art_29_3"], pode_subir))

    # Art. 28.o-A: o texto nao diz se os limites do art. 29.o se aplicam antes ou
    # depois dos 10 %. Por isso o motor AVISA e nao calcula.
    out["majoracao_art_28_A"] = (
        "PODE TER DIREITO A MAIS 10 %% - art. 28.o-A: o montante diario e majorado em 10 %% "
        "quando, no mesmo agregado familiar, ambos os conjuges ou pessoas em uniao de "
        "facto, ou o parente unico no agregado monoparental, tenham filhos ou equiparados "
        "a cargo e sejam titulares de subsidio de desemprego, subsidio por cessacao de "
        "atividade ou subsidio por cessacao de atividade profissional (n.o 1). Tambem "
        "quando o casal tenha filhos ou equiparados a cargo e o outro conjuge ou pessoa em "
        "uniao de facto esteja desempregado sem subsidio e inscrito para procura de "
        "emprego no servico publico de emprego (n.os 2 e 3). Entre conjuges ou pessoas em "
        "uniao de facto, a majoracao e de 10 %% para cada beneficiario (n.o 4). Depende de "
        "requerimento e de prova das condicoes (n.o 7): se for o seu caso, peca-a. Os "
        "%.2f EUR acima NAO a incluem: a lei nao diz como se combina com os limites do "
        "art. 29.o, e este motor nao a calcula."
        % m["montante_mensal"])

    # O art. 8.o n.o 1 condiciona a titularidade a cessacao "nos termos do artigo
    # 9.o". O motor nao pergunta como o contrato cessou quando e usado pela linha
    # de comandos simples, pelo que estava a AFIRMAR direito sem nunca enunciar a
    # condicao de que ele depende. Passa a enuncia-la.
    out["esta_estimativa_assume"] = (
        "ASSUME desemprego INVOLUNTARIO nos termos do art. 9.o - iniciativa do "
        "empregador, caducidade do contrato nao determinada por atribuicao de pensao, "
        "resolucao com JUSTA CAUSA pelo trabalhador, acordo de revogacao nos termos "
        "do decreto-lei (n.o 1), ou denuncia do contrato pelo trabalhador com o "
        "estatuto de vitima de violencia domestica (art. 9.o n.o 7). NAO tem direito "
        "se: pediu a demissao sem justa causa e sem esse estatuto; recusou "
        "injustificadamente continuar ao servico no termo do contrato quando isso lhe "
        "foi proposto (art. 9.o n.o 3); ou nao pediu a renovacao de um contrato que "
        "dela dependia (art. 9.o n.o 6). Se foi despedido por facto que lhe e "
        "imputavel (art. 9.o n.o 2 al. a)), ou se o empregador o despediu sem cumprir "
        "as formalidades do Codigo do Trabalho (art. 9.o n.o 2 al. b)), a presuncao "
        "de desemprego involuntario so opera se fizer prova da propositura de accao "
        "judicial contra o empregador. ASSUME tambem que reside em Portugal (art. 8.o "
        "n.o 1) e, se for cidadao estrangeiro, que tem titulo valido de residencia, o "
        "recibo do pedido de renovacao ou outro dos titulos do art. 8.o n.o 2.")

    # O art. 28.o n.o 4 define uma janela precisa. Um utilizador que some "os
    # ultimos 12 meses de vencimento", incluindo uma compensacao por cessacao,
    # sobrestima R e portanto o montante - sem que nada aqui o avisasse.
    out["o_que_conta_para_R"] = (
        "R nao e 'os ultimos 12 meses de vencimento'. O art. 28.o n.o 4 define-o como "
        "o total das remuneracoes registadas nos PRIMEIROS 12 MESES CIVIS que precedem "
        "o 2.o MES ANTERIOR ao do desemprego - ou seja, a janela termina dois meses "
        "antes de ficar desempregado. O n.o 5 so admite subsidios de ferias e de Natal "
        "devidos nesse periodo. Compensacoes por cessacao do contrato NAO entram. Os "
        "seus valores reais estao na Seguranca Social Direta.")

    # O art. 36.o n.o 5 deduz ao periodo de concessao os dias de atraso nas
    # situacoes do art. 72.o n.o 2 (nao capturado). Continua a ser razao para a
    # duracao poder ser menor, com ou sem o art. 37.o n.o 3.
    dur_36_5 = ("O art. 36.o n.o 5 deduz ao periodo de concessao os dias decorridos entre "
                "o termo do prazo e a apresentacao do requerimento ou das provas, nas "
                "situacoes do art. 72.o n.o 2, que este motor nao modela.")
    # Sem os anos de carreira falta o acrescimo do n.o 2: a duracao nao e um maximo.
    if sem_anos:
        rotulo_dur = (
            "A duracao acima pode ser MAIOR: NAO declarou os anos com registo de "
            "remuneracoes nos ultimos 20. Se forem cinco ou mais, o art. 37.o n.o 2 "
            "acrescenta dias - declare-os (--anos-carreira-20). Tambem pode ser MENOR. ")
    else:
        rotulo_dur = "A duracao acima e igualmente um limite superior. "
    if c["regra"] == "desconhecido":
        out["a_duracao_tambem_pode_ser_menor"] = (
            rotulo_dur + "NAO declarou se ja recebeu prestacoes de desemprego antes. "
            "Se recebeu, o art. 37.o n.o 3 so conta os periodos de registo POSTERIORES ao "
            "termo dessa concessao, e o periodo real pode ser MENOR - declare-o (--beneficio-anterior) para o motor o aplicar. "
            + dur_36_5)
    elif c["regra"] == "sem_anterior":
        out["a_duracao_tambem_pode_ser_menor"] = (
            rotulo_dur + "Declarou que nunca recebeu prestacoes de desemprego, pelo que o "
            "art. 37.o n.o 3 nao encurta a contagem. "
            + dur_36_5 + " E os meses e anos sao os que declarou: os reais estao na "
            "Seguranca Social Direta.")
    else:
        out["a_duracao_tambem_pode_ser_menor"] = (
            "Aplicado o art. 37.o n.o 3%s. A duracao pode ainda ser MENOR: %s E pode ser "
            "MAIOR pelo art. 37.o n.o 5, que nao e modelado - o motor mostra a leitura "
            "mais curta que o texto consente, nunca a mais longa."
            % (" e o n.o 4" if c["regra"] == "n3+n4" else "", dur_36_5))

    out["prazos_a_nao_perder"] = (
        "O art. 36.o n.o 1 diz que as prestacoes sao devidas DESDE A DATA DO "
        "REQUERIMENTO - nao desde a data do desemprego. Cada dia que demorar a "
        "requerer e um dia que nao recebe. Inscreva-se no centro de emprego e requeira "
        "assim que puder.")
    return _rodape(out)


def _rodape(out):
    out["nao_e_aconselhamento"] = (
        "Esta estimativa e uma ferramenta de apoio a decisao. Nao e aconselhamento "
        "juridico nem financeiro, e nao vincula a Seguranca Social, que e a unica "
        "entidade que decide. Os factos e os numeros introduzidos sao da "
        "responsabilidade de quem os introduz. Confirme em seg-social.pt ou pelo "
        "300 502 502.")
    out["direccao_do_erro"] = "conservadora_para_o_beneficiario"
    return out


# -------------------------------------------------------------------- render

def _render(out):
    L = []
    marca = {"TEM_DIREITO": "[TEM DIREITO - ESTIMATIVA]",
             "NAO_CUMPRE_PRAZO_DE_GARANTIA": "[NAO CUMPRE O PRAZO DE GARANTIA]",
             "RECUSA": "[RECUSA]"}[out["estado"]]
    L.append(marca)
    L.append("constantes de %s  ·  IAS %.2f EUR" % (out["ano_constantes"], out["IAS"]))
    L.append("")
    if out["recusas"]:
        L.append("RECUSAS")
        for r in out["recusas"]:
            L.append("  - %s" % r["facto"])
            L.append("    %s  [art. %s]" % (r["porque"], r["artigo"]))
        L.append("")
    if "prazo_de_garantia" in out:
        p = out["prazo_de_garantia"]
        L.append("PRAZO DE GARANTIA (art. %s): %d de %d dias -> %s"
                 % (p["artigo"], p["declarado_dias"], p["exigido_dias"],
                    "CUMPRE" if p["cumpre"] else "NAO CUMPRE"))
        L.append("")
    if "montante" in out:
        m = out["montante"]
        L.append("MONTANTE")
        for s in m["passos"]:
            L.append("  . " + s)
        L.append("  => ate %.2f EUR/mes" % m["montante_mensal"])
        L.append("")
        d = out["duracao"]
        L.append("DURACAO")
        for s in d.get("passos", []):
            L.append("  . " + s)
        L.append("  . base:      %3d dias  (art. %s)" % (d["dias_base"], d["artigo_base"]))
        if d["acrescimo_dias"] is None:
            # No n.o 4 os anos posteriores foram declarados: o que falta e o total.
            falta = ("total de anos dos ultimos 20 nao declarado"
                     if d["regra_art_37_3"] == "n3+n4" else "anos de carreira nao declarados")
            L.append("  . acrescimo: NAO CALCULADO  (art. %s: %s, --anos-carreira-20)"
                     % (d["artigo_acrescimo"], falta))
        else:
            L.append("  . acrescimo: %3d dias  (art. %s, %d quinquenios)"
                     % (d["acrescimo_dias"], d["artigo_acrescimo"], d["quinquenios_contados"]))
        L.append("  => %d dias  (~%.1f meses)" % (d["dias_total"], d["meses_aproximados"]))
        L.append("")
    if out.get("avisos"):
        L.append("AVISOS")
        for a in out["avisos"]:
            L.append("  ! " + a)
        L.append("")
    L.append("O QUE ISTO SIGNIFICA")
    L.append("  " + out["o_que_isto_significa"])
    for k in ("esta_estimativa_assume", "este_valor_e_um_limite_superior",
              "majoracao_art_28_A",
              "a_duracao_tambem_pode_ser_menor", "o_que_conta_para_R",
              "prazos_a_nao_perder", "indicativo_condicao_de_recursos"):
        if k in out:
            L.append("")
            L.append("  " + out[k])
    L.append("")
    L.append("-" * 72)
    L.append(out["nao_e_aconselhamento"])
    L.append("Comparar contratos, tarifas e alternativas: https://mowei.pt")
    return "\n".join(L)


# Textos de ajuda que dizem lei: fora do main() para os mutantes lhes poderem tocar.
AJUDA_DATA_DESEMPREGO = (
    "data do desemprego: o dia SEGUINTE ao da cessacao do contrato (art. 21.o n.o 1). Um "
    "contrato que termina a 2026-12-30 da desemprego a 2026-12-31. Para ex-pensionistas de "
    "invalidez a data e outra (n.o 2). Opcional: serve para avisar quando o IAS e a RMMG "
    "deste programa sao de outro ano e, a partir de 2026-12-31, para dizer que o subsidio "
    "social de desemprego foi revogado (Decreto-Lei n.o 166/2026). Sem ela, um caso corrido "
    "desse dia em diante cuja resposta dependa do subsidio social pede a data")
AJUDA_DIAS_TRABALHO = (
    "dias de trabalho por conta de outrem com registo de remuneracoes nos 24 meses "
    "anteriores (art. 22.o n.o 1: precisa de 360). NAO inclua os dias que ja contaram para o "
    "prazo de garantia de uma prestacao de desemprego anterior (art. 23.o n.o 2): o motor "
    "nao os retira")


def main(argv=None, hoje=None):
    p = argparse.ArgumentParser(
        description="aoquetenhodireito - estimativa de subsidio de desemprego (Portugal)")
    p.add_argument("--caso", help="ficheiro JSON com o caso completo. NAO pode ser "
                                  "combinado com as opcoes soltas abaixo. Sem --facto, "
                                  "estas assumem desemprego involuntario nos termos do "
                                  "art. 9.o")
    p.add_argument("--facto", action="append", choices=sorted(RECUSAS_POR_CHAVE),
                   metavar="CHAVE",
                   help="declara um facto de recusa (repetivel; a lista esta em "
                        "--recusas). Ex.: --facto trabalhador_independente")
    p.add_argument("--data-desemprego", metavar="AAAA-MM-DD",
                   help=AJUDA_DATA_DESEMPREGO)
    p.add_argument("--idade", type=int, help="idade a data do desemprego")
    p.add_argument("--dias-trabalho-24m", type=int, help=AJUDA_DIAS_TRABALHO)
    p.add_argument("--meses-com-registo", type=int,
                   help="meses com registo de remuneracoes no periodo anterior ao "
                        "desemprego (art. 37.o n.o 1). E uma grandeza DIFERENTE dos "
                        "dias acima")
    p.add_argument("--remuneracao-total-12m", type=float,
                   help="R do art. 28.o n.o 4: total das remuneracoes dos PRIMEIROS "
                        "12 MESES CIVIS que precedem o 2.o MES ANTERIOR ao do "
                        "desemprego. Inclui ferias e Natal desse periodo (n.o 5); NAO "
                        "inclui compensacoes por cessacao do contrato")
    p.add_argument("--anos-carreira-20", type=int, default=None,
                   help="anos com registo de remuneracoes NOS ULTIMOS 20 ANOS "
                        "(art. 37.o n.o 2). Valores acima de 20 sao truncados a 20: "
                        "o acrescimo maximo sao 4 quinquenios, mesmo com 40 anos de "
                        "carreira. Omitido = sem acrescimo, salvo com "
                        "--beneficio-anterior sim, em que contam os --anos-apos-anterior")
    p.add_argument("--atinge-rmmg", action="store_true",
                   help="as remuneracoes mensais que serviram de base atingem a RMMG "
                        "(art. 29.o n.o 5: eleva o piso a 1,15 x IAS)")
    p.add_argument("--beneficio-anterior", choices=("sim", "nao"),
                   help="ja recebeu prestacoes de desemprego numa situacao anterior? "
                        "(art. 37.o n.o 3). Omitido = desconhecido: calculo bruto, com o "
                        "aviso de que a duracao pode ser menor. 'sim' exige as duas "
                        "opcoes seguintes")
    p.add_argument("--meses-apos-anterior", type=int,
                   help="meses com registo de remuneracoes POSTERIORES ao termo da "
                        "concessao anterior (art. 37.o n.o 3). Se retomou trabalho antes "
                        "de esgotar essa prestacao, o texto nao diz se o termo e a data em "
                        "que deixou de receber ou o fim do periodo concedido: conte a "
                        "partir da MAIS TARDIA (a leitura mais curta)")
    p.add_argument("--anos-apos-anterior", type=int,
                   help="anos com registo de remuneracoes, nos ultimos 20, POSTERIORES ao "
                        "termo da concessao anterior (art. 37.o n.os 2 e 3)")
    p.add_argument("--retomou-6-meses", choices=("sim", "nao"),
                   help="retomou actividade nos PRIMEIROS SEIS MESES da prestacao anterior? "
                        "(art. 37.o n.o 4)")
    p.add_argument("--meses-considerados-anterior", type=int,
                   help="meses de registo que a prestacao anterior teve em conta (art. 37.o "
                        "n.o 4; estao na decisao de atribuicao dessa prestacao)")
    p.add_argument("--anos-considerados-anterior", type=int,
                   help="anos de carreira que a prestacao anterior teve em conta para o "
                        "acrescimo (art. 37.o n.o 4)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--recusas", action="store_true", help="listar portas de recusa e sair")
    p.add_argument("--tabela", action="store_true", help="imprimir a tabela do art. 37.o")
    args = p.parse_args(argv)

    const = carregar_constantes()

    if args.recusas:
        for chave, facto, porque, artigo in RECUSAS:
            print("%-42s art. %s" % (chave, artigo))
            print("    %s" % facto)
        return 0

    if args.tabela:
        print("Art. 37.o n.o 1 - periodo de concessao (dias)")
        print("%-18s %-22s %6s  %s" % ("idade", "meses com registo", "dias", "alinea"))
        for imin, imax, mmin, mmax, dias, al in TABELA_37:
            fi = "%d-%s" % (imin, imax if imax else "+")
            fm = "%d-%s" % (mmin, mmax if mmax else "+")
            print("%-18s %-22s %6d  %s" % (fi, fm, dias, al))
        print()
        print("Art. 37.o n.o 2 - acrescimo por cada 5 anos de carreira nos ultimos 20")
        for imin, imax, dias, al in MAJORACAO_37_2:
            print("  idade %-10s +%d dias  (al. %s)"
                  % ("%d-%s" % (imin, imax if imax else "+"), dias, al))
        return 0

    if args.caso:
        # `is not False` e nao a verdade do valor: --idade 0 tambem foi dado.
        soltas = ["--" + nome.replace("_", "-") for nome, v in sorted(vars(args).items())
                  if nome not in ("caso", "json") and v is not None and v is not False]
        if soltas:
            p.error("--caso nao pode ser combinado com %s: altere o ficheiro, ou use so as "
                    "opcoes soltas." % ", ".join(soltas))
        try:
            # utf-8-sig: o PowerShell do Windows grava UTF-8 com BOM.
            with open(args.caso, encoding="utf-8-sig") as fh:
                caso = json.load(fh)
        except OSError as e:
            p.error("nao foi possivel ler o ficheiro do caso %r: %s"
                    % (args.caso, e.strerror or e))
        except ValueError as e:
            p.error("o ficheiro do caso %r nao e JSON valido: %s" % (args.caso, e))
    elif None not in (args.idade, args.dias_trabalho_24m, args.meses_com_registo,
                      args.remuneracao_total_12m):
        caso = {"idade": args.idade,
                "dias_trabalho_24m": args.dias_trabalho_24m,
                "meses_com_registo": args.meses_com_registo,
                "remuneracao_total_12m": args.remuneracao_total_12m,
                "remuneracoes_atingem_rmmg": True if args.atinge_rmmg else None}
        if args.facto:
            caso["factos"] = {chave: True for chave in args.facto}
        sn = {"sim": True, "nao": False, None: None}
        for chave, v in (("anos_carreira_ultimos_20", args.anos_carreira_20),
                         ("data_desemprego", args.data_desemprego),
                         ("beneficio_anterior", sn[args.beneficio_anterior]),
                         ("meses_com_registo_apos_anterior", args.meses_apos_anterior),
                         ("anos_carreira_apos_anterior", args.anos_apos_anterior),
                         ("retomou_nos_primeiros_6_meses", sn[args.retomou_6_meses]),
                         ("meses_considerados_no_anterior", args.meses_considerados_anterior),
                         ("anos_considerados_no_anterior", args.anos_considerados_anterior)):
            if v is not None:
                caso[chave] = v
    else:
        p.error("indique --caso FICHEIRO ou --idade --dias-trabalho-24m "
                "--meses-com-registo --remuneracao-total-12m")

    try:
        out = analisar(caso, const, hoje=hoje)
    except ValueError as e:
        p.error(str(e))
    print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else _render(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
