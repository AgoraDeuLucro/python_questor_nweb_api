from unittest.mock import MagicMock, patch

import pytest

from py_questor_nweb import consulta

BASE = "http://100.71.98.63:7080"

RESPOSTA_REAL = {
    "FileReturn": "",
    "FormClass": "TnFrmConsultaPersonalizada",
    "Widgets": {
        "bottom": [
            {
                "Itens": [
                    {
                        "grids": [
                            {
                                "nomegrid": "nClientDataSet",
                                "keyExpr": "CODIGOEMPRESA;CODIGOESTAB",
                                "items": [
                                    {"CODIGOEMPRESA": "211", "CODIGOESTAB": "1", "INDICE": "1"}
                                ],
                                "totalcount": 1,
                            }
                        ]
                    }
                ]
            }
        ]
    },
}


def _resp(payload, status=200):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = payload
    return r


def _client():
    return consulta(base_url=BASE, print_error=False, headers={"Authorization": "Bearer x"}, timeout=5)


def _vazio(items, total=0):
    return {"Widgets": {"bottom": [{"Itens": [{"grids": [
        {"nomegrid": "nClientDataSet", "items": items, "totalcount": total}]}]}]}}


def test_resposta_real_retorna_211_1_e_monta_requisicao():
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(RESPOSTA_REAL)) as get:
        assert _client().codigos_empresa("15.759.644/0001-35") == ("211", "1")
    kw = get.call_args.kwargs
    assert kw["url"] == f"{BASE}/TnWebDMProcesso/ProcessoExecutar"
    assert kw["params"] == {"_AActionName": "nGemConsultaEmpresa"}
    assert kw["json"] == {"inscrfederal": "15.759.644/0001-35"}
    assert kw["headers"]["Content-Type"] == "application/json"
    assert kw["headers"]["Authorization"] == "Bearer x"


def test_cnpj_so_digitos_e_formatado():
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(RESPOSTA_REAL)) as get:
        assert _client().codigos_empresa("15759644000135") == ("211", "1")
    assert get.call_args.kwargs["json"] == {"inscrfederal": "15.759.644/0001-35"}


def test_cnpj_ja_formatado_nao_e_alterado():
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(RESPOSTA_REAL)) as get:
        _client().codigos_empresa("47.906.041/0001-05")
    assert get.call_args.kwargs["json"] == {"inscrfederal": "47.906.041/0001-05"}


@pytest.mark.parametrize("payload", [
    _vazio([], 0),
    _vazio([]),
    {},
    {"Widgets": {}},
    {"Widgets": {"bottom": []}},
    {"Widgets": {"bottom": [{"Itens": [{"grids": []}]}]}},
    _vazio([{}], 1),
])
def test_empresa_nao_encontrada_retorna_vazio(payload):
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(payload)):
        assert _client().codigos_empresa("15759644000135") == ("", "")


@pytest.mark.parametrize("chave", ["Error", "Erro", "error", "erro"])
def test_payload_de_erro_do_questor(chave):
    payload = {chave: "Formulário 'nGemConsultaEmpresa' não encontrado!"}
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(payload)):
        assert _client().codigos_empresa("15759644000135") == ("", "")


def test_erro_do_questor_com_widgets_ainda_retorna_vazio():
    payload = {**RESPOSTA_REAL, "Error": "falha"}
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(payload)):
        assert _client().codigos_empresa("15759644000135") == ("", "")


@pytest.mark.parametrize("status", [400, 401, 404, 500])
def test_erro_http_retorna_vazio(status):
    with patch("py_questor_nweb.wrapper.requests.get",
               return_value=_resp({"message": "x"}, status=status)):
        assert _client().codigos_empresa("15759644000135") == ("", "")


def test_codigos_nulos_viram_vazio():
    payload = _vazio([{"CODIGOEMPRESA": None, "CODIGOESTAB": "None"}], 1)
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(payload)):
        assert _client().codigos_empresa("15759644000135") == ("", "")


def test_codigos_numericos_viram_string():
    payload = _vazio([{"CODIGOEMPRESA": 211, "CODIGOESTAB": 1}], 1)
    with patch("py_questor_nweb.wrapper.requests.get", return_value=_resp(payload)):
        assert _client().codigos_empresa("15759644000135") == ("211", "1")


@pytest.mark.parametrize("cnpj", ["", None, "123", "1575964400013", "157596440001355", "abc"])
def test_cnpj_invalido_levanta_valueerror_sem_requisicao(cnpj):
    with patch("py_questor_nweb.wrapper.requests.get") as get:
        with pytest.raises(ValueError):
            _client().codigos_empresa(cnpj)
    get.assert_not_called()


def test_formatar_cnpj():
    assert consulta.formatar_cnpj("15759644000135") == "15.759.644/0001-35"
    assert consulta.formatar_cnpj("15.759.644/0001-35") == "15.759.644/0001-35"
