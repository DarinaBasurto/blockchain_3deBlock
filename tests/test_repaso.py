"""Cuestionarios de repaso al final de cada paso de la UI."""

from __future__ import annotations

import re

import pytest

from repaso import LETRAS, REPASO

# valor = (sección + pregunta) mod 4 → posición: 0=C, 1=A, 2=B, 3=D
POSICION = {0: 2, 1: 0, 2: 1, 3: 3}

RUTAS = {1: "/", 2: "/red", 3: "/pos", 4: "/cadena", 5: "/zkp", 6: "/bitacora"}


def test_hay_seis_secciones_con_diez_preguntas():
    assert sorted(REPASO) == [1, 2, 3, 4, 5, 6]
    for seccion, datos in REPASO.items():
        assert len(datos["preguntas"]) == 10, seccion


@pytest.mark.parametrize("seccion", sorted(REPASO))
def test_cada_pregunta_tiene_cuatro_opciones_distintas(seccion):
    for numero, p in enumerate(REPASO[seccion]["preguntas"], start=1):
        assert len(p["opciones"]) == 4, (seccion, numero)
        assert len(set(p["opciones"])) == 4, (seccion, numero)
        assert p["pregunta"].strip() and p["explicacion"].strip()


@pytest.mark.parametrize("seccion", sorted(REPASO))
def test_posicion_de_la_respuesta_correcta(seccion):
    for numero, p in enumerate(REPASO[seccion]["preguntas"], start=1):
        esperada = POSICION[(seccion + numero) % 4]
        assert p["correcta"] == esperada, (
            f"Sección {seccion}, pregunta {numero}: "
            f"la correcta debe ir en {LETRAS[esperada]}, está en {LETRAS[p['correcta']]}"
        )


@pytest.mark.parametrize("seccion, ruta", sorted(RUTAS.items()))
def test_cada_pagina_muestra_su_repaso(client, seccion, ruta):
    html = client.get(ruta).get_data(as_text=True)
    assert html.count("data-repaso ") == 1
    assert f"Repaso · Paso {seccion:02d}" in html
    assert html.count('class="repaso-item"') == 10
    assert html.count('class="repaso-option"') == 40
    correctas = [int(c) for c in re.findall(r'data-correcta="(\d)"', html)]
    assert correctas == [p["correcta"] for p in REPASO[seccion]["preguntas"]]
    # El repaso va antes de la navegación entre pasos.
    assert html.index("data-repaso ") < html.index('class="page-nav"')
    # La regla interna de posición no se muestra en la página.
    assert "mod 4" not in html
