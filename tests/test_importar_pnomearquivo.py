"""pNomeArquivo em importacao.importar: params_extras prevalece sobre o nome do ZIP."""
from unittest.mock import patch

from py_questor_nweb import importacao

NOME_ZIP = "lote_001.zip"
BASE64_ZIP = "dGVzdA=="


def _body(params_extras=None):
    client = importacao(base_url="http://localhost:7080", print_error=False, timeout=5)
    with patch.object(client, "processar", return_value={}) as processar:
        client.importar(
            tipo="CTe",
            movimento="entrada",
            codigo_empresa="1",
            codigo_estab="1",
            data_inicial="01/11/2026",
            data_final="30/11/2026",
            nome_zip=NOME_ZIP,
            base64_zip=BASE64_ZIP,
            params_extras=params_extras,
        )
    assert processar.call_count == 1
    action, body = processar.call_args.args
    assert action == "TnArqDPImportarArqCTe"
    return body


def test_cte_params_extras_vazio_preserva_pnomearquivo():
    body = _body({"pNomeArquivo": "", "pTipoImportarcao": "2", "pPermitirErros": "2"})
    assert body["pNomeArquivo"] == ""
    assert body["pTipoImportarcao"] == "2"
    assert body["pNomePasta_DIRABRIR"] == {"filename": NOME_ZIP, "data": BASE64_ZIP}


def test_nfe_params_extras_mascara_xml_preserva_pnomearquivo():
    # importar() is shared by NFe/NFCe/CTe; the action name follows `tipo`.
    client = importacao(base_url="http://localhost:7080", print_error=False, timeout=5)
    with patch.object(client, "processar", return_value={}) as processar:
        client.importar(
            tipo="NFe",
            movimento="entrada",
            codigo_empresa="1",
            codigo_estab="1",
            data_inicial="01/11/2026",
            data_final="30/11/2026",
            nome_zip=NOME_ZIP,
            base64_zip=BASE64_ZIP,
            params_extras={"pNomeArquivo": "*.xml", "pMovimento": "1"},
        )
    action, body = processar.call_args.args
    assert action == "TnArqDPImportarLctoFisNFEXML"
    assert body["pNomeArquivo"] == "*.xml"
    assert body["pNomePasta_DIRABRIR"] == {"filename": NOME_ZIP, "data": BASE64_ZIP}


def test_sem_pnomearquivo_em_extras_usa_nome_do_zip():
    body = _body({"pPermitirErros": "2"})
    assert body["pNomeArquivo"] == NOME_ZIP
    assert body["pNomePasta_DIRABRIR"] == {"filename": NOME_ZIP, "data": BASE64_ZIP}


def test_extras_none_usa_nome_do_zip():
    body = _body(None)
    assert body["pNomeArquivo"] == NOME_ZIP
    assert body["pNomePasta_DIRABRIR"]["filename"] == NOME_ZIP
    assert body["pNomePasta_DIRABRIR"]["data"] == BASE64_ZIP
