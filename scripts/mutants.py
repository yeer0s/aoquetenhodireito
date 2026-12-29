#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mutantes dirigidos aos INVARIANTES DE PRODUTO.

O `--self-test` do sweep corrompe a aritmetica, e a aritmetica e a parte facil.
Os checks que realmente protegem quem usa isto - rotular o valor como limite
superior, nunca prometer um montante, encaminhar quem falha o prazo para o
subsidio social, avisar que o prazo conta desde o requerimento - nunca foram
vistos a ficar vermelhos.

Um check que nunca ficou vermelho nao esta testado: esta observado.

Cada mutante desliga UM comportamento e nomeia o check que TEM de o apanhar.
Se o check sobreviver ao mutante, o check nao vale nada.
"""

import contextlib
import io
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import desemprego  # noqa: E402
import sweep       # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def _correr():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = sweep.correr()
    return {n: ok for n, ok, _ in res}


def _patch_analisar(transform):
    orig = desemprego.analisar

    def patched(*a, **k):
        return transform(orig(*a, **k))
    desemprego.analisar = patched
    return lambda: setattr(desemprego, "analisar", orig)


def m_sem_rotulo_limite_superior():
    """Deixa de dizer que o valor e um limite superior (art. 29.º n.os 2-3)."""
    def t(out):
        out.pop("este_valor_e_um_limite_superior", None)
        return out
    return _patch_analisar(t)


def m_promete_o_valor():
    """Passa a prometer o montante em vez de o estimar."""
    def t(out):
        if out["estado"] == "TEM_DIREITO":
            out["o_que_isto_significa"] = "Vai receber %.2f EUR por mes." % \
                out["montante"]["montante_mensal"]
        return out
    return _patch_analisar(t)


def m_beco_sem_saida():
    """Quem falha o prazo de garantia deixa de ser encaminhado para o art. 22.º n.os 2-3."""
    def t(out):
        if out["estado"] == "NAO_CUMPRE_PRAZO_DE_GARANTIA":
            out["o_que_isto_significa"] = "Nao cumpre o prazo de garantia de 360 dias."
        return out
    return _patch_analisar(t)


def m_sem_aviso_do_fim_do_social():
    """Encaminha para o subsidio social sem avisar que o DL 166/2026 o extingue a 31-12-2026."""
    def t(out):
        if out["estado"] == "NAO_CUMPRE_PRAZO_DE_GARANTIA":
            out["o_que_isto_significa"] = \
                out["o_que_isto_significa"].split(" ATENCAO:")[0]
        return out
    return _patch_analisar(t)


def _m_fim_do_social_em(ano, mes, dia):
    """Fábrica: move a data em que o DL 166/2026 revoga o subsídio social."""
    def aplicar():
        orig = desemprego.FIM_SUBSIDIO_SOCIAL
        desemprego.FIM_SUBSIDIO_SOCIAL = orig.replace(year=ano, month=mes, day=dia)
        return lambda: setattr(desemprego, "FIM_SUBSIDIO_SOCIAL", orig)
    return aplicar


def _m_regime_sem_data(regime, so_no_dia=False):
    """Fábrica: um caso SEM data deixa de pedir a data. `vigente` volta a oferecer o
    subsídio social; `revogado` afirma uma data que ninguém declarou. Com `so_no_dia`, só
    erra a 31-12-2026: a fronteira do dia da corrida um dia tarde."""
    def aplicar():
        orig = desemprego.regime_social

        def patched(data, hoje):
            r = orig(data, hoje)
            if r != "sem_data" or (so_no_dia and hoje.isoformat() != "2026-12-31"):
                return r
            return regime
        desemprego.regime_social = patched
        return lambda: setattr(desemprego, "regime_social", orig)
    return aplicar


def m_sem_data_pede_sempre():
    """Pede a data a um caso sem data corrido ANTES de 31-12-2026, que tem de ficar igual."""
    orig = desemprego.regime_social
    desemprego.regime_social = lambda data, hoje: (
        "sem_data" if data is None else orig(data, hoje))
    return lambda: setattr(desemprego, "regime_social", orig)


def m_sem_aviso_do_requerimento():
    """Deixa de avisar que o art. 36.º n.º 1 conta desde o REQUERIMENTO."""
    def t(out):
        out.pop("prazos_a_nao_perder", None)
        return out
    return _patch_analisar(t)


def m_mais_salario_menos_subsidio():
    """Quebra a monotonia: acima de certo ponto, mais salario da menos subsidio."""
    orig = desemprego.montante_mensal

    def patched(R, c, rmmg=None):
        out = orig(R, c, rmmg)
        if R > 20000:
            out["montante_mensal"] = round(out["montante_mensal"] * 0.5, 2)
        return out
    desemprego.montante_mensal = patched
    return lambda: setattr(desemprego, "montante_mensal", orig)


def m_quinquenios_arredondam():
    """Arredonda os quinquenios em vez de os truncar: 9 anos passariam a dar 2."""
    orig = desemprego.periodo_concessao

    def patched(idade, meses, anos20=0):
        base, acr, al, q, alm = orig(idade, meses, anos20)
        passo = {25: 30, 35: 30, 45: 45, 55: 60}
        p = 30 if idade < 40 else (45 if idade < 50 else 60)
        q2 = int(round(float(anos20) / 5.0))
        return base, p * q2, al, q2, alm
    desemprego.periodo_concessao = patched
    return lambda: setattr(desemprego, "periodo_concessao", orig)


def m_constantes_sem_fonte():
    """Uma constante anual sem o diploma que a fixa e um numero inventado."""
    orig = desemprego.carregar_constantes

    def patched(*a, **k):
        c = orig(*a, **k)
        c["IAS"]["fonte"] = ""
        return c
    desemprego.carregar_constantes = patched
    return lambda: setattr(desemprego, "carregar_constantes", orig)


def m_derivados_desalinhados():
    """Os derivados deixam de bater certo com o IAS - o espelho mente."""
    orig = desemprego.carregar_constantes

    def patched(*a, **k):
        c = orig(*a, **k)
        c["derivados"]["tecto_mensal_2_5_IAS"] = 9999.99
        return c
    desemprego.carregar_constantes = patched
    return lambda: setattr(desemprego, "carregar_constantes", orig)


def m_facto_desconhecido_silencioso():
    """Ignora factos de recusa que nao reconhece, em vez de rebentar."""
    orig = desemprego.analisar

    def patched(caso, *a, **k):
        caso = dict(caso)
        caso["factos"] = {k2: v for k2, v in (caso.get("factos") or {}).items()
                          if k2 in desemprego.RECUSAS_POR_CHAVE}
        return orig(caso, *a, **k)
    desemprego.analisar = patched
    return lambda: setattr(desemprego, "analisar", orig)


def m_quinquenios_sem_tecto():
    """Remove o tecto de 20 anos do art. 37.º n.º 2 — o defeito real de 2026-07-27.

    Uma carreira de 30 anos voltava a dar 6 quinquénios e 900 dias onde a lei dá
    780. Note-se que ambos os caminhos tinham a omissão, pelo que o crosscheck
    ficava verde: este mutante ataca o que só um caso dourado e um check dedicado
    conseguem apanhar.
    """
    orig = desemprego.periodo_concessao

    def patched(idade, meses, anos20=0):
        base, acr, al, q, alm = orig(idade, meses, anos20)
        p = 30 if idade < 40 else (45 if idade < 50 else 60)
        q2 = int(anos20) // 5          # sem o min(.., 20)
        return base, p * q2, al, q2, alm
    desemprego.periodo_concessao = patched
    return lambda: setattr(desemprego, "periodo_concessao", orig)


def m_sem_assuncao_involuntariedade():
    """Deixa de enunciar que a estimativa assume desemprego involuntário (art. 9.º)."""
    def t(out):
        out.pop("esta_estimativa_assume", None)
        return out
    return _patch_analisar(t)


def m_sem_caveat_da_duracao():
    """Deixa de dizer que a duração também é um limite superior (arts. 37.º n.º 3 e 36.º n.º 5)."""
    def t(out):
        out.pop("a_duracao_tambem_pode_ser_menor", None)
        return out
    return _patch_analisar(t)


def m_acrescimo_omitido_volta_a_zero():
    """Volta a mostrar 0 dias de acréscimo quando os anos de carreira não foram declarados."""
    def t(out):
        d = out.get("duracao", {})
        if d and d["acrescimo_dias"] is None:
            d["acrescimo_dias"] = d["quinquenios_contados"] = 0
        return out
    return _patch_analisar(t)


def m_n4_sem_total_volta_a_zero():
    """O resumo do n.º 4 sem o total de anos volta a dizer «mais 0 dias»."""
    def t(out):
        if "os anos do n.o 4 nao foram somados" in out["o_que_isto_significa"]:
            out["o_que_isto_significa"] = (
                "mais 0 dias de acrescimo pelo n.o 2 (0 quinquenios de carreira)")
        return out
    return _patch_analisar(t)


def m_n4_bloco_volta_a_zero():
    """O bloco DURACAO e o JSON do n.º 4 sem o total de anos voltam a dizer 0 dias."""
    def t(out):
        d = out.get("duracao", {})
        if d and d["regra_art_37_3"] == "n3+n4" and d["acrescimo_dias"] is None:
            d["acrescimo_dias"] = d["quinquenios_contados"] = 0
        return out
    return _patch_analisar(t)


def m_sem_janela_de_R():
    """Deixa de explicar a janela de R do art. 28.º n.º 4."""
    def t(out):
        out.pop("o_que_conta_para_R", None)
        return out
    return _patch_analisar(t)


def _patch_contagem(transform):
    orig = desemprego.contagem_37_3_4

    def patched(meses, anos, caso):
        return transform(orig, meses, anos, caso or {})
    desemprego.contagem_37_3_4 = patched
    return lambda: setattr(desemprego, "contagem_37_3_4", orig)


def m_ignora_37_3():
    """Esquece o art. 37.º n.º 3: conta o registo TODO mesmo com prestação anterior.

    É exactamente o motor da v1.0.0 perante quem já recebeu subsídio.
    """
    def t(orig, meses, anos, caso):
        c = orig(meses, anos, caso)
        c["meses"], c["anos"] = meses, anos or 0
        return c
    return _patch_contagem(t)


def m_37_4_sem_tecto_do_declarado():
    """Soma o período do n.º 4 sem o limitar ao total declarado: a parte passa o todo."""
    def t(orig, meses, anos, caso):
        c = orig(meses, anos, caso)
        if c["regra"] == "n3+n4":
            c["meses"] = caso["meses_com_registo_apos_anterior"] + \
                caso["meses_considerados_no_anterior"]
            c["anos"] = caso["anos_carreira_apos_anterior"] + \
                caso["anos_considerados_no_anterior"]
        return c
    return _patch_contagem(t)


def m_ausente_cala_o_37_3():
    """Sem histórico declarado, deixa de nomear o art. 37.º n.º 3 na ressalva da duração."""
    def t(out):
        if out.get("duracao", {}).get("regra_art_37_3") == "desconhecido":
            out["a_duracao_tambem_pode_ser_menor"] = (
                "A duracao acima e igualmente um limite superior.")
        return out
    return _patch_analisar(t)


def m_anterior_sem_contagem_usa_bruto():
    """Prestação anterior declarada sem contagens: cai em silêncio na contagem bruta."""
    def t(orig, meses, anos, caso):
        if caso.get("beneficio_anterior") is True and (
                caso.get("meses_com_registo_apos_anterior") is None
                or caso.get("anos_carreira_apos_anterior") is None):
            return {"meses": meses, "anos": anos, "regra": "desconhecido",
                    "passos": [], "avisos": []}
        return orig(meses, anos, caso)
    return _patch_contagem(t)


def _m_aviso_vazio(chave):
    """Fabrica: o aviso continua na saida, mas VAZIO. Um check que so olhe para a
    presenca da chave nao da por nada."""
    def aplicar():
        def t(out):
            if chave in out:
                out[chave] = ""
            return out
        return _patch_analisar(t)
    return aplicar


def m_sem_citacao_do_art_36():
    """Tira a citação do art. 36.º n.º 1 do aviso do requerimento: uma asserção por
    `"36"` deixá-lo-ia vivo, por causa dos `360` dias do prazo de garantia."""
    def t(out):
        if "prazos_a_nao_perder" in out:
            out["prazos_a_nao_perder"] = out["prazos_a_nao_perder"].replace(
                "O art. 36.o n.o 1 diz", "A lei diz")
        return out
    return _patch_analisar(t)


def m_rmmg_de_outro_ano():
    """A RMMG fica com o ano anterior sob um `ano_vigente` actual."""
    orig = desemprego.carregar_constantes

    def patched(*a, **k):
        c = orig(*a, **k)
        c["RMMG"]["ano"] = c["RMMG"]["ano"] - 1
        return c
    desemprego.carregar_constantes = patched
    return lambda: setattr(desemprego, "carregar_constantes", orig)


def m_chave_de_topo_ignorada():
    """Volta a ignorar chaves de topo desconhecidas: `facto` em vez de `factos`."""
    orig = desemprego.analisar

    def patched(caso, *a, **k):
        caso = {k2: v for k2, v in caso.items() if k2 in desemprego.CHAVES_CASO}
        return orig(caso, *a, **k)
    desemprego.analisar = patched
    return lambda: setattr(desemprego, "analisar", orig)


def m_sem_tecto_do_iliquido():
    """Remove o tecto do art. 29.º n.º 3: o piso volta a poder exceder o salário ilíquido."""
    orig = desemprego.montante_mensal

    def patched(R, c, rmmg=None):
        out = orig(R, c, rmmg)
        piso = (1.15 if rmmg else 1.0) * c["IAS"]["valor"]
        if out["montante_mensal"] < piso:
            out["montante_mensal"] = round(piso, 2)
        return out
    desemprego.montante_mensal = patched
    return lambda: setattr(desemprego, "montante_mensal", orig)


def _trocar(valor, antigo, novo):
    """Troca texto em todas as strings de uma saida (dicts e listas incluidos)."""
    if isinstance(valor, str):
        return valor.replace(antigo, novo)
    if isinstance(valor, dict):
        return {k: _trocar(v, antigo, novo) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return type(valor)(_trocar(v, antigo, novo) for v in valor)
    return valor


def _m_frase(antigo, novo=""):
    """Fábrica: uma frase da saída desaparece ou é invertida. Se a frase já não existir, o
    mutante não muda nada e SOBREVIVE: fica à vista."""
    return lambda: _patch_analisar(lambda out: _trocar(out, antigo, novo))


def _m_frase_em(estado, antigo, novo=""):
    """Fábrica: o mesmo, mas só nas saídas com esse `estado`. Uma frase comum a duas saídas
    precisa de um mutante por saída: com um só, bastava uma delas estar testada."""
    return lambda: _patch_analisar(
        lambda out: _trocar(out, antigo, novo) if out["estado"] == estado else out)


def _m_atributo(modulo, nome, antigo, novo):
    """Fábrica: o mesmo numa constante de texto (ou lista de textos) de um módulo."""
    def aplicar():
        orig = getattr(modulo, nome)
        setattr(modulo, nome, _trocar(orig, antigo, novo))
        return lambda: setattr(modulo, nome, orig)
    return aplicar


def _m_documento(ficheiro, antigo, novo):
    """Fábrica: o mesmo num ficheiro do repositório, tal como o sweep o lê."""
    def aplicar():
        orig = sweep._ler

        def patched(*p):
            texto = orig(*p)
            return texto.replace(antigo, novo) if p[-1] == ficheiro else texto
        sweep._ler = patched
        return lambda: setattr(sweep, "_ler", orig)
    return aplicar


GOLDEN_TEXTO = "golden-cita-o-que-tem-de-citar"
DOCUMENTOS = "documentos-dizem-o-que-o-motor-faz"
AJUDA = "linha-de-comandos-falha-fechado"

MUTANTES = [
    # DL 166/2026, art. 61.o n.o 2: quem ja e titular, e o caso que fica por decidir.
    ("sem-a-frase-do-61-2",
     _m_frase("A quem ja e titular desse subsidio, o art. 61.o n.o 2 do mesmo decreto-lei "
              "garante a continuidade ate ao termo do periodo de concessao. "), GOLDEN_TEXTO),
    ("frase-do-61-cita-o-n1",
     _m_frase("o art. 61.o n.o 2 do mesmo", "o art. 61.o n.o 1 do mesmo"), GOLDEN_TEXTO),
    # Desemprego anterior a 31-12-2026: os dois pontos em aberto e o artigo da condicao de
    # recursos, em cada uma das duas saidas que os dizem.
    ("61-2-na-vespera-cita-o-n1",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", "se o art. 61.o n.o 2 do",
                 "se o art. 61.o n.o 1 do"), GOLDEN_TEXTO),
    ("61-2-na-recusa-cita-o-n1",
     _m_frase_em("RECUSA", "se o art. 61.o n.o 2 do", "se o art. 61.o n.o 1 do"),
     GOLDEN_TEXTO),
    ("vespera-sem-pontos-em-aberto",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", desemprego.PONTOS_EM_ABERTO), GOLDEN_TEXTO),
    ("recusa-sem-pontos-em-aberto",
     _m_frase_em("RECUSA", desemprego.PONTOS_EM_ABERTO), GOLDEN_TEXTO),
    ("vespera-pontos-decididos",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", "este motor nao decide: se o art",
                 "este motor decide: se o art"), GOLDEN_TEXTO),
    ("recusa-pontos-decididos",
     _m_frase_em("RECUSA", "este motor nao decide: se o art", "este motor decide: se o art"),
     GOLDEN_TEXTO),
    ("vespera-sem-pedido-apresentado",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", "pendente, ou apresentado, depois de",
                 "pendente depois de"), GOLDEN_TEXTO),
    ("recusa-sem-pedido-apresentado",
     _m_frase_em("RECUSA", "pendente, ou apresentado, depois de", "pendente depois de"),
     GOLDEN_TEXTO),
    ("vespera-sem-subsidio-que-se-esgota",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", "; e que prestacao se segue a um subsidio "
                 "de desemprego que se esgote depois dessa data"), GOLDEN_TEXTO),
    ("recusa-sem-subsidio-que-se-esgota",
     _m_frase_em("RECUSA", "; e que prestacao se segue a um subsidio de desemprego que se "
                 "esgote depois dessa data"), GOLDEN_TEXTO),
    ("vespera-condicao-cita-o-27",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", "condicao de recursos (art. 8.o n.o 1 do",
                 "condicao de recursos (art. 27.o do"), GOLDEN_TEXTO),
    ("recusa-condicao-cita-o-27",
     _m_frase_em("RECUSA", "condicao de recursos (art. 8.o n.o 1 do",
                 "condicao de recursos (art. 27.o do"), GOLDEN_TEXTO),
    ("vespera-majoracao-cita-o-8",
     _m_frase_em("NAO_CUMPRE_PRAZO_DE_GARANTIA", "majoracao por desemprego (art. 27.o do",
                 "majoracao por desemprego (art. 8.o do"), GOLDEN_TEXTO),
    ("recusa-majoracao-cita-o-8",
     _m_frase_em("RECUSA", "majoracao por desemprego (art. 27.o do",
                 "majoracao por desemprego (art. 8.o do"), GOLDEN_TEXTO),
    # O art. 33.o esta declarado no DL 220/2006, mas nao capturado no DL 166/2026.
    ("recusa-cita-artigo-166-sem-captura",
     _m_atributo(desemprego, "RECUSAS", "art. 61.o n.o 2 do", "art. 33.o n.o 2 do"),
     "lei-artigos-capturados"),
    ("regresso-ao-trabalho-cita-o-n1",
     _m_frase("O art. 61.o n.o 2 do Decreto-Lei", "O art. 61.o n.o 1 do Decreto-Lei"),
     GOLDEN_TEXTO),
    ("sem-regresso-ao-trabalho", _m_frase(desemprego.REGRESSO_AO_TRABALHO), GOLDEN_TEXTO),
    ("regresso-ao-trabalho-decidido",
     _m_frase("este motor nao sabe se isso abrange", "isso abrange"), GOLDEN_TEXTO),
    ("pontos-em-aberto-decididos",
     _m_frase("e este motor nao decide: se essa", "e este motor decide: se essa"),
     GOLDEN_TEXTO),
    ("sem-pedido-pendente",
     _m_frase("se essa garantia abrange um pedido ainda pendente, ou apresentado, depois "
              "dessa data; e "), GOLDEN_TEXTO),
    ("sem-subsidio-que-se-esgota",
     _m_frase("; e que prestacao se segue a um subsidio de desemprego que se esgote depois "
              "dela"), GOLDEN_TEXTO),
    ("sem-a-via-e-outra",
     _m_frase("Para desemprego a partir de 31-12-2026 a via e outra. "), GOLDEN_TEXTO),
    # A PSU: nem calculada, nem so com as condicoes do art. 27.o.
    ("sem-nao-calcula-a-psu",
     _m_frase("Este motor nao calcula a PSU nem sabe", "Este motor nao sabe"), GOLDEN_TEXTO),
    ("psu-sem-condicoes-gerais",
     _m_frase("depende ainda das condicoes gerais", "nao depende das condicoes gerais"),
     GOLDEN_TEXTO),
    ("psu-condicoes-do-27-completas",
     _m_frase("Condicoes proprias da majoracao, que se juntam as condicoes gerais da PSU "
              "indicadas a seguir:", "Condicoes:"), GOLDEN_TEXTO),
    ("psu-sem-limite-de-rendimentos",
     _m_frase("serem inferiores ao valor da PSU", "serem superiores ao valor da PSU"),
     GOLDEN_TEXTO),
    ("psu-sem-excepcao-da-vitima",
     _m_frase("salvo se lhe tiver sido", "mesmo que lhe tenha sido"), GOLDEN_TEXTO),
    ("psu-condicoes-verificadas",
     _m_frase("este motor nao verifica nenhuma destas condicoes",
              "este motor verifica estas condicoes"), GOLDEN_TEXTO),
    # Art. 21.o n.o 1: a data do desemprego.
    ("pedido-da-data-no-dia-da-cessacao",
     _m_frase("o dia SEGUINTE ao da cessacao", "o dia da cessacao"), GOLDEN_TEXTO),
    ("ajuda-data-no-dia-da-cessacao",
     _m_atributo(desemprego, "AJUDA_DATA_DESEMPREGO", "o dia SEGUINTE ao da", "o dia da"),
     AJUDA),
    ("ajuda-social-ainda-em-vigor",
     _m_atributo(desemprego, "AJUDA_DATA_DESEMPREGO", "foi revogado", "continua em vigor"),
     AJUDA),
    # Art. 23.o n.o 2: dias ja usados num prazo de garantia anterior.
    ("dias-anteriores-voltam-a-contar",
     _m_frase("NAO sao considerados para o prazo", "sao considerados para o prazo"),
     GOLDEN_TEXTO),
    ("motor-diz-que-retira-os-dias",
     _m_frase("Este motor NAO retira esses dias", "Este motor retira esses dias"),
     GOLDEN_TEXTO),
    ("ajuda-inclui-dias-anteriores",
     _m_atributo(desemprego, "AJUDA_DIAS_TRABALHO", "NAO inclua", "Inclua"), AJUDA),
    # Os mesmos factos nos documentos e nos pontos cegos.
    ("pontos-cegos-dias-voltam-a-contar",
     _m_atributo(sweep.oracle, "BLIND_SPOTS", "nao contam para um novo", "contam para um novo"),
     "pontos-cegos-declarados"),
    ("pontos-cegos-psu-verificada",
     _m_atributo(sweep.oracle, "BLIND_SPOTS", "o motor NAO as verifica", "o motor verifica-as"),
     "pontos-cegos-declarados"),
    ("readme-data-no-dia-da-cessacao",
     _m_documento("README.md", "means unemployment on 2026-12-31",
                  "means unemployment on 2026-12-30"), DOCUMENTOS),
    ("readme-pt-data-no-dia-da-cessacao",
     _m_documento("README.pt.md", "dá desemprego a 2026-12-31", "dá desemprego a 2026-12-30"),
     DOCUMENTOS),
    ("skill-data-no-dia-da-cessacao",
     _m_documento("SKILL.md", "dá desemprego a 2026-12-31", "dá desemprego a 2026-12-30"),
     DOCUMENTOS),
    ("skill-so-o-diz-sem-data",
     _m_documento("SKILL.md", "a saída di-lo, com data anterior ou sem data",
                  "a saída di-lo, só sem data"), DOCUMENTOS),
    # A condicao de recursos da PSU e do art. 8.o, tambem nos documentos.
    ("readme-condicao-cita-o-27",
     _m_documento("README.md", "a means-tested household benefit (art. 8.º n.º 1",
                  "a means-tested household benefit (art. 27.º"), DOCUMENTOS),
    ("readme-pt-condicao-cita-o-27",
     _m_documento("README.pt.md", "condição de recursos (art. 8.º n.º 1",
                  "condição de recursos (art. 27.º"), DOCUMENTOS),
    ("aviso-condicao-cita-o-27",
     _m_documento("AVISO-FORMAL.md", "(art. 8.º n.º 1), sem listar as condições",
                  "e cita o art. 27.º em vez do art. 8.º"), DOCUMENTOS),
    ("aviso-en-condicao-cita-o-27",
     _m_documento("AVISO-FORMAL.md", "(art. 8.º n.º 1), without listing the conditions",
                  "and cites art. 27.º instead of art. 8.º"), DOCUMENTOS),
    ("pontos-cegos-condicao-cita-o-27",
     _m_atributo(sweep.oracle, "BLIND_SPOTS", "(art. 8.o n.o 1), sem listar as condicoes",
                 "e cita o art. 27.o em vez do art. 8.o"), "pontos-cegos-declarados"),
    ("aviso-dias-retirados",
     _m_documento("AVISO-FORMAL.md", "**não retira** esses dias", "retira esses dias"),
     DOCUMENTOS),
    ("captura-sem-o-art-23",
     _m_documento("dl-220-2006.md", "### Artigo 23.º", "### Artigo"), "lei-artigos-capturados"),
    ("aviso-limite-superior-vazio", _m_aviso_vazio("este_valor_e_um_limite_superior"),
     "valor-sempre-rotulado-como-limite-superior"),
    ("aviso-requerimento-vazio", _m_aviso_vazio("prazos_a_nao_perder"),
     "avisa-que-conta-desde-o-requerimento"),
    ("caveat-da-duracao-vazio", _m_aviso_vazio("a_duracao_tambem_pode_ser_menor"),
     "duracao-tambem-rotulada-como-limite-superior"),
    ("janela-de-R-vazia", _m_aviso_vazio("o_que_conta_para_R"), "explica-a-janela-de-R"),
    ("sem-aviso-28-A", _m_aviso_vazio("majoracao_art_28_A"),
     "valor-sempre-rotulado-como-limite-superior"),
    ("sem-citacao-do-art-36", m_sem_citacao_do_art_36, "golden-cita-o-que-tem-de-citar"),
    ("rmmg-de-outro-ano", m_rmmg_de_outro_ano, "constantes-do-ano-corrente"),
    ("chave-de-topo-ignorada", m_chave_de_topo_ignorada, "facto-desconhecido-rebenta"),
    ("sem-tecto-do-iliquido", m_sem_tecto_do_iliquido, "golden-montante"),
    ("ignora-37-3", m_ignora_37_3, "art-37-3-encurta-quando-deve"),
    ("37-4-sem-tecto-do-declarado", m_37_4_sem_tecto_do_declarado,
     "art-37-3-nunca-alonga-a-duracao"),
    ("ausente-cala-o-37-3", m_ausente_cala_o_37_3, "art-37-3-ausente-igual-a-v1-e-avisa"),
    ("anterior-sem-contagem-usa-bruto", m_anterior_sem_contagem_usa_bruto,
     "art-37-3-declarado-sem-contagem-rebenta"),
    ("quinquenios-sem-tecto", m_quinquenios_sem_tecto,
     "acrescimo-limitado-a-4-quinquenios"),
    ("sem-assuncao-involuntariedade", m_sem_assuncao_involuntariedade,
     "declara-a-assuncao-de-involuntariedade"),
    ("sem-caveat-da-duracao", m_sem_caveat_da_duracao,
     "duracao-tambem-rotulada-como-limite-superior"),
    ("acrescimo-omitido-volta-a-zero", m_acrescimo_omitido_volta_a_zero,
     "duracao-tambem-rotulada-como-limite-superior"),
    ("n4-sem-total-volta-a-zero", m_n4_sem_total_volta_a_zero,
     "duracao-tambem-rotulada-como-limite-superior"),
    ("n4-bloco-volta-a-zero", m_n4_bloco_volta_a_zero,
     "duracao-tambem-rotulada-como-limite-superior"),
    ("sem-janela-de-R", m_sem_janela_de_R, "explica-a-janela-de-R"),
    ("sem-rotulo-limite-superior", m_sem_rotulo_limite_superior,
     "valor-sempre-rotulado-como-limite-superior"),
    ("promete-o-valor", m_promete_o_valor, "nunca-promete-um-valor"),
    ("beco-sem-saida", m_beco_sem_saida, "falhar-o-prazo-encaminha-para-o-social"),
    ("sem-aviso-do-fim-do-social", m_sem_aviso_do_fim_do_social,
     "falhar-o-prazo-avisa-o-fim-do-social"),
    ("social-revogado-ainda-oferecido", _m_fim_do_social_em(9999, 12, 31),
     "falhar-o-prazo-encaminha-para-o-social"),
    ("social-revogado-um-dia-antes", _m_fim_do_social_em(2026, 12, 30),
     "falhar-o-prazo-avisa-o-fim-do-social"),
    ("social-revogado-um-dia-depois", _m_fim_do_social_em(2027, 1, 1),
     "falhar-o-prazo-avisa-o-fim-do-social"),
    ("sem-data-oferece-o-social", _m_regime_sem_data("vigente"),
     "falhar-o-prazo-encaminha-para-o-social"),
    ("sem-data-afirma-data-posterior", _m_regime_sem_data("revogado"),
     "falhar-o-prazo-encaminha-para-o-social"),
    ("sem-data-um-dia-depois", _m_regime_sem_data("vigente", so_no_dia=True),
     "falhar-o-prazo-avisa-o-fim-do-social"),
    ("sem-data-pede-sempre", m_sem_data_pede_sempre,
     "falhar-o-prazo-avisa-o-fim-do-social"),
    ("sem-aviso-do-requerimento", m_sem_aviso_do_requerimento,
     "avisa-que-conta-desde-o-requerimento"),
    ("mais-salario-menos-subsidio", m_mais_salario_menos_subsidio,
     "monotonia-salario-e-carreira"),
    ("quinquenios-arredondam", m_quinquenios_arredondam, "golden-duracao"),
    ("constantes-sem-fonte", m_constantes_sem_fonte, "constantes-tem-fonte"),
    ("derivados-desalinhados", m_derivados_desalinhados,
     "derivados-batem-certo-com-IAS-e-RMMG"),
    ("facto-desconhecido-silencioso", m_facto_desconhecido_silencioso,
     "facto-desconhecido-rebenta"),
]


def main():
    base = _correr()
    vivos = [n for n, ok in base.items() if not ok]
    if vivos:
        print("ABORTADO: o gate ja esta vermelho: %s" % vivos)
        return 1

    # Um alvo que ja nao existe no sweep tornaria o mutante num SOBREVIVENTE mudo:
    # `res.get(alvo)` devolveria None e `None is False` e falso, pelo que renomear
    # um check desarmaria silenciosamente o mutante que o protege. Aconteceu no
    # projecto irmao. Alvo desconhecido passa a ser erro, nao sobrevivencia.
    fantasmas = [(n, alvo) for n, _, alvo in MUTANTES if alvo not in base]
    if fantasmas:
        for n, alvo in fantasmas:
            print("ERRO: o mutante '%s' aponta para '%s', que nao existe no sweep. "
                  "Foi renomeado? Este mutante nao estava a testar nada." % (n, alvo))
        return 1

    print("%-32s %-44s %s" % ("MUTANTE", "CHECK QUE O DEVE APANHAR", "RESULTADO"))
    print("-" * 94)
    sobreviventes = []
    for nome, aplicar, alvo in MUTANTES:
        restaurar = aplicar()
        try:
            res = _correr()
        finally:
            restaurar()
        apanhado = res.get(alvo) is False
        print("%-32s %-44s %s" % (nome, alvo, "MORTO (bom)" if apanhado else "SOBREVIVEU"))
        if not apanhado:
            sobreviventes.append((nome, alvo))

    if any(not ok for ok in _correr().values()):
        print("\nFALHA: os mutantes nao foram totalmente revertidos")
        return 1

    print()
    if sobreviventes:
        for nome, alvo in sobreviventes:
            print("SOBREVIVENTE: '%s' nao foi apanhado por '%s' - o check nao protege nada"
                  % (nome, alvo))
        return 1
    print("%d/%d mutantes mortos - todos os invariantes de produto estao mesmo a guardar"
          % (len(MUTANTES), len(MUTANTES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
