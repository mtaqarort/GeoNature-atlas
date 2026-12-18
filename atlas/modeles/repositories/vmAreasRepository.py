# -*- coding:utf-8 -*-

import ast

from sqlalchemy import distinct, select
from sqlalchemy.sql.expression import func, and_
from sqlalchemy.dialects.postgresql import array

from flask import current_app, url_for
from werkzeug.exceptions import NotFound
from atlas.modeles.entities.vmAreas import (
    VmAreas,
    VmBibAreasTypes,
    VmCorAreas,
    VmAreaStatTaxonomyGroup,
    VmAreaStats,
    VmAreasWithObs,
)
from atlas.modeles.entities.vmObservations import VmObservations
from atlas.modeles.entities.vmTaxons import VmTaxonArea
from atlas.env import db


def getAllAreas(session):
    req = session.query(distinct(VmAreas.area_name), VmAreas.id_area).all()
    areaList = list()
    for r in req:
        temp = {"label": r[0], "value": r[1]}
        areaList.append(temp)
    return areaList


def searchAreas(search, limit=50):
    like_search = "%" + search.replace(" ", "%") + "%"

    query = (
        db.session.query(VmAreasWithObs)
        .filter(func.unaccent(VmAreasWithObs.area_name).ilike(func.unaccent(like_search)))
        .filter(VmAreasWithObs.type_code.in_(current_app.config["TYPE_TERRITOIRE_SHEET"]))
        .order_by(VmAreasWithObs.area_name)
        .limit(limit)
    )

    results = query.all()
    return [{"label": r.area_name, "value": r.id_area, "type_name": r.type_name} for r in results]


def getAreaFromIdArea(id_area):
    area = (
        db.session.query(
            VmAreas.area_name,
            VmAreas.id_area,
            VmAreas.area_code,
            VmAreas.description,
            VmAreas.additional_data,
            VmAreas.area_geojson,
            VmBibAreasTypes.type_name,
        )
        .join(VmBibAreasTypes, VmAreas.id_type == VmBibAreasTypes.id_type)
        .filter(VmAreas.id_area == id_area)
        .one_or_none()
    )

    if not area:
        raise NotFound()
    area_dict = {
        "areaName": area.area_name,
        "areaID": str(area.id_area),
        "areaCode": str(area.area_code),
        "areaGeoJson": ast.literal_eval(area.area_geojson),
        "typeName": area.type_name,
        "description": area.description,
        "presentation": getAreaPresentation(area.additional_data),
        "areasParent": [],
    }

    subquery = (
        db.session.query(VmCorAreas.id_area_parent)
        .filter(VmCorAreas.id_area == id_area)
        .subquery()
    )

    areas_parent = (
        db.session.query(
            VmAreas.area_name,
            VmAreas.id_area,
            VmAreas.area_code,
            VmBibAreasTypes.type_code,
            VmBibAreasTypes.type_name,
        )
        .join(subquery, subquery.c.id_area_parent == VmAreas.id_area)
        .join(VmBibAreasTypes, VmBibAreasTypes.id_type == VmAreas.id_type)
        .all()
    )

    areas_parent_serialized = [
        {
            "areaName": area.area_name,
            "areaID": str(area.id_area),
            "areaCode": str(area.area_code),
            "typeCode": str(area.type_code),
            "typeName": area.type_name,
        }
        for area in areas_parent
    ]
    area_dict["areasParent"] = areas_parent_serialized
    return area_dict


def _is_safe_link(url):
    return isinstance(url, str) and url.strip().lower().startswith(("http://", "https://", "/"))


def _resolve_image_url(url):
    """URL absolue (http/https ou //), chemin absolu (/...), ou nom de fichier
    placé dans atlas/static/custom/images/."""
    url = url.strip()
    if url.lower().startswith(("http://", "https://", "//", "/")):
        return url
    return url_for("static", filename="custom/images/" + url.lstrip("./"))


def getAreaPresentation(additional_data):
    """Image principale et liens du bloc de présentation d'une fiche zonage,
    lus dans additional_data -> 'atlas' (colonne de atlas.vm_l_areas).

    Retourne {"image": {"url", "alt", "credit"} | None, "links": [{"label", "url"}]},
    ou None si rien n'est renseigné.
    """
    if not isinstance(additional_data, dict):
        return None
    data = additional_data.get("atlas")
    if not isinstance(data, dict):
        return None

    image = None
    raw_image = data.get("image")
    if isinstance(raw_image, dict):
        url = raw_image.get("url")
        if isinstance(url, str) and url.strip():
            image = {
                "url": _resolve_image_url(url),
                "alt": raw_image.get("alt") or "",
                "credit": raw_image.get("credit") or None,
            }

    links = []
    raw_links = data.get("links")
    for link in raw_links if isinstance(raw_links, list) else []:
        if not isinstance(link, dict) or not _is_safe_link(link.get("url")):
            continue
        url = link["url"].strip()
        label = link.get("label")
        label = label.strip() if isinstance(label, str) and label.strip() else url
        links.append({"label": label, "url": url})

    if image is None and not links:
        return None
    return {"image": image, "links": links}


def getAreasByTaxon(cd_ref):
    """Return a list of areas when a taxon is present
    ⚠ : areas smaller than the sensibilty level or diffusion are excluded

    Parameters
    ----------
    cd_ref : int

    Returns
    -------
    list<dict>
        _description_
    """
    results = (
        (db.session.execute(select(func.atlas.find_all_taxons_childs(cd_ref)))).scalars().all()
    )
    taxons = [cd_ref]
    for r in results:
        taxons.append(r)

    param = {"taxonsList": taxons, "list_id_type": current_app.config["TYPE_TERRITOIRE_SHEET"]}
    results = (
        db.session.query(
            distinct(VmAreas.id_area).label("id_area"),
            VmAreas.area_name.label("area_name"),
            VmBibAreasTypes.type_code.label("type_code"),
            VmBibAreasTypes.type_name.label("type_name"),
        )
        .join(
            VmTaxonArea,
            and_(
                VmAreas.id_area == VmTaxonArea.id_area,
                VmTaxonArea.cd_ref == func.any(array(param["taxonsList"])),
            ),
        )
        .join(VmBibAreasTypes, VmAreas.id_type == VmBibAreasTypes.id_type)
        .filter(VmBibAreasTypes.type_code == func.any(array(param["list_id_type"])))
        .order_by(VmBibAreasTypes.type_name.asc(), VmAreas.area_name.asc())
        .all()
    )

    areas = {}
    nb_territory = 0
    nb_area_type = 0
    for r in results:
        municipality = {
            "id_area": r.id_area,
            "area_name": r.area_name,
            "type_name": r.type_name,
        }
        if r.type_code not in areas:
            areas[r.type_code] = []
            nb_area_type += 1
        areas[r.type_code].append(municipality)
        nb_territory += 1
    areas["length"] = nb_territory
    areas["nb_area_type"] = nb_area_type
    return areas


def get_species_by_taxonomic_group(id_area):
    """
    Get number of species by taxonimy group:
    """
    result = (
        db.session.query(
            VmAreaStatTaxonomyGroup.nb_species.label("nb_species"),
            VmAreaStatTaxonomyGroup.group2_inpn.label("group2_inpn"),
            VmAreaStatTaxonomyGroup.nb_taxon_patrimonial.label("nb_taxon_patrimonial"),
            VmAreaStatTaxonomyGroup.nb_taxon_menace.label("nb_threatened"),
            VmAreaStatTaxonomyGroup.nb_species_in_teritory.label("nb_species_in_teritory"),
        )
        .filter(VmAreaStatTaxonomyGroup.id_area == id_area)
        .all()
    )
    info_chart = dict()
    for r in result:
        info_chart[r.group2_inpn] = {
            "nb_species": r.nb_species,
            "nb_patrimonial": r.nb_taxon_patrimonial,
            "nb_threatened": r.nb_threatened,
            "nb_species_in_teritory": r.nb_species_in_teritory,
        }
    return info_chart


def get_nb_observations_taxonomic_group(id_area):
    """
    Get number of species by taxonimy group:
    """
    result = (
        db.session.query(
            VmAreaStatTaxonomyGroup.nb_obs.label("nb_obs"),
            VmAreaStatTaxonomyGroup.group2_inpn.label("group2_inpn"),
        )
        .filter(VmAreaStatTaxonomyGroup.id_area == id_area)
        .all()
    )
    info_chart = dict()
    for r in result:
        info_chart[r.group2_inpn] = r.nb_obs
    return info_chart


def getStatsByArea(id_area):
    result = db.session.query(VmAreaStats).filter(VmAreaStats.id_area == id_area).one_or_none()
    if not result:
        raise NotFound()
    return result.as_dict()
