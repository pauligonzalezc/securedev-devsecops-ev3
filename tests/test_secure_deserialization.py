"""Pruebas de seguridad para VULN-04 (deserialización insegura)."""

import json
import pickle

import pytest

from app.secure_deserialization import UnsafeFileError, load_data


@pytest.fixture
def data_dir(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    (d / "ok.json").write_text(json.dumps({"usuario": "alice"}), encoding="utf-8")
    (d / "lista.json").write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    # Archivo pickle: nunca debe deserializarse.
    (d / "payload.pkl").write_bytes(pickle.dumps({"x": 1}))
    (tmp_path / "secreto.json").write_text("{}", encoding="utf-8")
    return d


def test_json_valido(data_dir):
    assert load_data("ok.json", data_dir) == {"usuario": "alice"}


def test_pickle_rechazado(data_dir):
    with pytest.raises(UnsafeFileError):
        load_data("payload.pkl", data_dir)


@pytest.mark.parametrize("ruta", ["../secreto.json", "/etc/passwd", "../../etc/hosts"])
def test_path_traversal_rechazado(data_dir, ruta):
    with pytest.raises(UnsafeFileError):
        load_data(ruta, data_dir)


def test_estructura_invalida(data_dir):
    with pytest.raises(UnsafeFileError):
        load_data("lista.json", data_dir)


def test_archivo_inexistente(data_dir):
    with pytest.raises(FileNotFoundError):
        load_data("noexiste.json", data_dir)
