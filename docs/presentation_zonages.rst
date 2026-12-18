==============================================
Bloc de présentation des fiches zonage (/area)
==============================================

Chaque fiche zonage (``/area/<id_area>``) peut afficher un bloc « Présentation générale »
composé de :

- une **image principale** (avec texte alternatif et crédit),
- une **description** (HTML),
- une liste de **liens** (site web officiel, documents...).

Le bloc s'affiche si ``AFFICHAGE_TAB_AREA_GENERAL_PRESENTATION = True`` (valeur par défaut)
et qu'au moins une de ces informations est renseignée.

Où stocker les informations
===========================

Tout se renseigne dans la table ``ref_geo.l_areas`` de **GeoNature** (base mère) :

- ``description`` (texte) : la description de la zone. Le HTML est accepté
  (paragraphes, gras, listes...). Elle est déjà exposée par ``atlas.vm_l_areas``.
- ``additional_data`` (jsonb) : l'image et les liens, sous une clé ``atlas``
  (pour ne pas entrer en conflit avec d'autres usages de cette colonne) :

.. code-block:: json

    {
      "atlas": {
        "image": {
          "url": "https://exemple.org/photo.jpg",
          "alt": "Vue du marais au printemps",
          "credit": "© Jean Dupont"
        },
        "links": [
          {"label": "Site officiel", "url": "https://exemple.org"},
          {"label": "Plan de gestion (PDF)", "url": "https://exemple.org/plan.pdf"}
        ]
      }
    }

``image.url`` peut être :

- une URL absolue (``https://...``) ;
- un simple nom de fichier (``marais.jpg``) : le fichier est alors cherché dans
  ``atlas/static/custom/images/``.

Seuls les liens en ``http://``, ``https://`` ou commençant par ``/`` sont affichés.

Exemple de requête (à exécuter dans la base GeoNature) :

.. code-block:: sql

    UPDATE ref_geo.l_areas
    SET description = '<p>Le marais de ... est un site remarquable pour ...</p>',
        additional_data = COALESCE(additional_data, '{}'::jsonb) || jsonb_build_object('atlas', '{
            "image": {"url": "marais.jpg", "alt": "Vue du marais", "credit": "© Jean Dupont"},
            "links": [{"label": "Site officiel", "url": "https://exemple.org"}]
        }'::jsonb)
    WHERE id_area = 123;

Vue matérialisée
================

L'image et les liens sont exposés à l'application par ``atlas.vm_area_presentation``
(``data/atlas/19.vm_area_presentation.sql``). Elle est rafraîchie par
``atlas.refresh_materialized_view_data()``, ou seule :

.. code-block:: sql

    SELECT atlas.refresh_materialized_view_area_presentation();

La description étant lue dans ``atlas.vm_l_areas``, une modification de
``description`` demande de rafraîchir cette vue :

.. code-block:: sql

    REFRESH MATERIALIZED VIEW CONCURRENTLY atlas.vm_l_areas;

Mise à jour d'un atlas déjà installé
====================================

Depuis le répertoire de l'atlas, avec les paramètres de ``atlas/configuration/settings.ini``
(``owner_atlas``, ``db_name``, ``user_pg``) :

.. code-block:: bash

    psql -h localhost -U <owner_atlas> -d <db_name> -v ON_ERROR_STOP=1 \
        -v reader_user=<user_pg> \
        -f data/atlas/19.vm_area_presentation.sql \
        -f data/atlas/18.refresh_materialized_view_data.sql

Puis redémarrer l'application (``sudo systemctl restart geonature-atlas``).

Tant que la vue n'existe pas, la fiche zonage fonctionne comme avant (seule la
description est affichée).

Personnaliser l'affichage
=========================

Le gabarit est ``atlas/templates/areaSheet/descArea.html`` et le style
``atlas/static/css/areaSheet.css`` (classes ``area_presentation*``).
