# -*- coding: utf-8 -*-
import pytest
from atlas.modeles.repositories import vmAreasRepository


@pytest.mark.usefixtures("vm_areas_with_obs_data")
def test_search_areas_basic(app):
    # Test recherche exacte
    res = vmAreasRepository.searchAreas("Test Area")
    assert any(r["label"] == "Test Area" and r["type_name"] == "COMMUNE" for r in res)

    # Test recherche partielle insensible à la casse
    res2 = vmAreasRepository.searchAreas("autre")
    assert any(r["label"] == "Autre Territoire" and r["type_name"] == "DEPARTEMENT" for r in res2)

    # Test aucun résultat
    res3 = vmAreasRepository.searchAreas("inexistant")
    assert res3 == []

    # Test limite
    res4 = vmAreasRepository.searchAreas("", limit=1)
    assert len(res4) == 1


def test_get_area_presentation(app):
    with app.test_request_context():
        data = {
            "population": 1000,
            "atlas": {
                "image": {
                    "url": "https://exemple.org/photo.jpg",
                    "alt": "Marais",
                    "credit": "© Test",
                },
                "links": [
                    {"label": "Site officiel", "url": "https://exemple.org"},
                    {"label": "Dangereux", "url": "javascript:alert(1)"},
                    {"url": "https://sans-label.org"},
                    "pas un objet",
                ],
            },
        }
        res = vmAreasRepository.getAreaPresentation(data)
        assert res["image"] == {
            "url": "https://exemple.org/photo.jpg",
            "alt": "Marais",
            "credit": "© Test",
        }
        assert res["links"] == [
            {"label": "Site officiel", "url": "https://exemple.org"},
            {"label": "https://sans-label.org", "url": "https://sans-label.org"},
        ]

        # Nom de fichier : servi depuis static/custom/images
        res = vmAreasRepository.getAreaPresentation({"atlas": {"image": {"url": "marais.jpg"}}})
        assert res["image"]["url"].endswith("/static/custom/images/marais.jpg")
        assert res["links"] == []

        # Rien d'exploitable : pas de bloc
        assert vmAreasRepository.getAreaPresentation(None) is None
        assert vmAreasRepository.getAreaPresentation({"population": 1000}) is None
        assert vmAreasRepository.getAreaPresentation({"atlas": "texte"}) is None
        assert vmAreasRepository.getAreaPresentation({"atlas": {"links": "pas une liste"}}) is None
