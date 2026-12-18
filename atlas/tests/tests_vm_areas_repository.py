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
    from atlas.env import db
    from atlas.modeles.entities.vmAreas import VmAreaPresentation

    db.session.add_all(
        [
            VmAreaPresentation(
                id_area=201,
                image_url="https://exemple.org/photo.jpg",
                image_alt="Marais",
                image_credit="© Test",
                links=[
                    {"label": "Site officiel", "url": "https://exemple.org"},
                    {"label": "Dangereux", "url": "javascript:alert(1)"},
                    {"url": "https://sans-label.org"},
                    "pas un objet",
                ],
            ),
            VmAreaPresentation(id_area=202, image_url="marais.jpg", links=[]),
            VmAreaPresentation(id_area=203, image_url=None, links=[]),
        ]
    )
    db.session.commit()

    with app.test_request_context():
        res = vmAreasRepository.getAreaPresentation(201)
        assert res["image"] == {
            "url": "https://exemple.org/photo.jpg",
            "alt": "Marais",
            "credit": "© Test",
        }
        assert res["links"] == [
            {"label": "Site officiel", "url": "https://exemple.org"},
            {"label": "https://sans-label.org", "url": "https://sans-label.org"},
        ]

        res = vmAreasRepository.getAreaPresentation(202)
        assert res["image"]["url"].endswith("/static/custom/images/marais.jpg")
        assert res["links"] == []

        # Rien de renseigné ou zone inconnue : pas de bloc
        assert vmAreasRepository.getAreaPresentation(203) is None
        assert vmAreasRepository.getAreaPresentation(999999) is None
